from decimal import Decimal, InvalidOperation

from flask import g, jsonify
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from ..errors import ApiError
from ..models import INSTRUCTOR, STUDENT, Assignment, Enrollment, Submission, User, db, now
from ..security import audit, require
from ..services import (body, bool_field, course_student_ids, date_field, delete_files, file_json, get_or_404,
                        int_field, iso, notify, open_assignment, open_course, store_pdf, teach_course, text_field,
                        user_json)
from . import api


# ---------- JSON ----------
def _assignment_json(a, **extra):
    c = a.course
    return {"id": a.id, "title": a.title, "instructions": a.instructions, "due_at": iso(a.due_at),
            "max_grade": a.max_grade, "allow_late": a.allow_late, "file": file_json(a.file),
            "open": now() <= a.due_at or a.allow_late,
            "course": {"id": c.id, "code": c.code, "title_ar": c.title_ar, "title_en": c.title_en}, **extra}


def _submission_json(s):
    return {"id": s.id, "status": s.status, "answer_text": s.answer_text, "file": file_json(s.file),
            "saved_at": iso(s.saved_at), "submitted_at": iso(s.submitted_at), "late": s.late,
            "grade": float(s.grade) if s.grade is not None else None, "feedback": s.feedback,
            "graded_at": iso(s.graded_at)}


def assignment_list(course_ids):
    """Assignments of the given courses with what matters to the current role."""
    rows = Assignment.query.filter(Assignment.course_id.in_(course_ids)).order_by(Assignment.due_at).all()
    ids = [a.id for a in rows]
    if g.user.role == STUDENT:
        mine = {s.assignment_id: s for s in Submission.query.filter(
            Submission.student_id == g.user.id, Submission.assignment_id.in_(ids))}
        return [_assignment_json(a, my_status=mine[a.id].status if a.id in mine else None,
                                 my_grade=float(mine[a.id].grade) if a.id in mine and mine[a.id].grade is not None
                                 else None) for a in rows]
    counts = {}
    for aid, status, n in db.session.execute(
            select(Submission.assignment_id, Submission.status, func.count())
            .where(Submission.assignment_id.in_(ids)).group_by(Submission.assignment_id, Submission.status)):
        counts[aid, status] = n
    return [_assignment_json(a, to_grade=counts.get((a.id, "submitted"), 0),
                             graded=counts.get((a.id, "graded"), 0)) for a in rows]


# ---------- assignments ----------
@api.get("/courses/<int:course_id>/assignments")
@require()
def list_assignments(course_id):
    open_course(course_id)
    return jsonify(items=assignment_list([course_id]))


def _fill(a, data):
    a.title = text_field(data, "title", 200)
    a.instructions = text_field(data, "instructions", 10_000, required=False)
    a.due_at = date_field(data, "due_at")
    a.max_grade = int_field(data, "max_grade", 1, 1000)
    a.allow_late = bool_field(data, "allow_late")


@api.post("/courses/<int:course_id>/assignments")
@require(INSTRUCTOR)
def create_assignment(course_id):
    course = teach_course(course_id)
    a = Assignment(course=course)
    with db.session.no_autoflush:
        _fill(a, body())
    if a.due_at <= now():
        raise ApiError("due_in_past", 400, "due_at")
    a.file = store_pdf(required=False)
    db.session.add(a)
    db.session.flush()
    if course.active:
        notify(course_student_ids(course.id), "new_assignment", a.title, f"#/assignments/{a.id}")
    audit("assignment_created", f"{course.code}: {a.title}")
    db.session.commit()
    return jsonify(_assignment_json(a)), 201


def _my_assignment(assignment_id):
    a = open_assignment(assignment_id)
    teach_course(a.course_id)
    return a


@api.get("/assignments/<int:assignment_id>")
@require()
def get_assignment(assignment_id):
    a = open_assignment(assignment_id)
    extra = {}
    if g.user.role == STUDENT:
        mine = Submission.query.filter_by(assignment_id=a.id, student_id=g.user.id).first()
        extra["submission"] = _submission_json(mine) if mine else None
    return jsonify(_assignment_json(a, **extra))


@api.put("/assignments/<int:assignment_id>")
@require(INSTRUCTOR)
def update_assignment(assignment_id):
    a, data = _my_assignment(assignment_id), body()
    _fill(a, data)
    top = db.session.query(func.max(Submission.grade)).filter(Submission.assignment_id == a.id).scalar()
    if top is not None and top > a.max_grade:
        raise ApiError("max_below_grades", 409, "max_grade")
    old, replacement = a.file_id, store_pdf(required=False)
    if replacement:
        a.file = replacement
        delete_files([old])
    elif bool_field(data, "remove_file") and old:
        a.file = None
        delete_files([old])
    audit("assignment_updated", a.title)
    db.session.commit()
    return jsonify(_assignment_json(a))


@api.delete("/assignments/<int:assignment_id>")
@require(INSTRUCTOR)
def delete_assignment(assignment_id):
    a = _my_assignment(assignment_id)
    files = db.session.scalars(select(Submission.file_id).where(Submission.assignment_id == a.id)).all() + [a.file_id]
    audit("assignment_deleted", a.title)
    db.session.delete(a)
    delete_files(files)
    db.session.commit()
    return jsonify(ok=True)


# ---------- the student's answer ----------
def _lock_my_submission(assignment_id):
    """Create the row if needed and lock it, so two devices cannot save at the same moment."""
    db.session.execute(insert(Submission).values(
        assignment_id=assignment_id, student_id=g.user.id, status="draft", answer_text="", feedback="",
        late=False, saved_at=now()).on_conflict_do_nothing())
    return Submission.query.filter_by(assignment_id=assignment_id, student_id=g.user.id) \
        .with_for_update(of=Submission).one()


@api.put("/assignments/<int:assignment_id>/draft")
@require(STUDENT)
def save_draft(assignment_id):
    a = open_assignment(assignment_id)
    answer = text_field(body(), "answer_text", 50_000, required=False)
    s = _lock_my_submission(a.id)
    if s.status != "draft":
        raise ApiError("already_submitted", 409)
    s.answer_text, s.saved_at = answer, now()
    db.session.commit()
    return jsonify(_submission_json(s))


@api.post("/assignments/<int:assignment_id>/submission")
@require(STUDENT)
def submit(assignment_id):
    a, data = open_assignment(assignment_id), body()
    late = now() > a.due_at
    if late and not a.allow_late:
        raise ApiError("deadline_passed", 409)
    answer = text_field(data, "answer_text", 50_000, required=False)
    upload = store_pdf(required=False)
    s = _lock_my_submission(a.id)
    if s.status == "graded":
        raise ApiError("already_graded", 409)
    old = s.file_id
    if upload:
        s.file = upload
    elif bool_field(data, "remove_file"):
        s.file = None
    if not answer and s.file is None:
        raise ApiError("empty_answer", 400, "answer_text")
    s.answer_text, s.status, s.late = answer, "submitted", late
    s.saved_at = s.submitted_at = now()
    if old and (s.file is None or s.file.id != old):
        delete_files([old])
    notify([a.course.instructor_id], "new_submission", a.title, f"#/assignments/{a.id}")
    audit("assignment_submitted", a.title)
    db.session.commit()
    return jsonify(_submission_json(s)), 201


@api.delete("/assignments/<int:assignment_id>/draft")
@require(STUDENT)
def discard_draft(assignment_id):
    a = open_assignment(assignment_id)
    Submission.query.filter_by(assignment_id=a.id, student_id=g.user.id, status="draft").delete()
    db.session.commit()
    return jsonify(ok=True)


# ---------- grading ----------
@api.get("/assignments/<int:assignment_id>/submissions")
@require(INSTRUCTOR)
def list_submissions(assignment_id):
    """Every enrolled student, including those who have not submitted. Drafts stay private."""
    a = _my_assignment(assignment_id)
    done = {s.student_id: s for s in Submission.query.filter(
        Submission.assignment_id == a.id, Submission.status != "draft")}
    enrolled = select(Enrollment.student_id).where(Enrollment.course_id == a.course_id)
    students = User.query.filter(User.id.in_(enrolled) | User.id.in_(list(done))).order_by(User.name_en).all()
    return jsonify(items=[{"student": {**user_json(u), "university_no": u.university_no},
                           "submission": _submission_json(done[u.id]) if u.id in done else None} for u in students])


@api.put("/submissions/<int:submission_id>/grade")
@require(INSTRUCTOR)
def grade(submission_id):
    s = get_or_404(Submission, submission_id)
    a = _my_assignment(s.assignment_id)
    data = body()
    try:
        value = Decimal(str(data.get("grade", "")).strip())
        if not value.is_finite() or not 0 <= value <= a.max_grade:
            raise InvalidOperation
        value = round(value, 2)
    except InvalidOperation:
        raise ApiError("invalid_grade", 400, "grade") from None
    feedback = text_field(data, "feedback", 5000, required=False)
    db.session.refresh(s, with_for_update={"of": Submission})
    if s.status == "draft":
        raise ApiError("not_submitted", 409)
    s.grade, s.feedback, s.status, s.graded_at = value, feedback, "graded", now()
    notify([s.student_id], "graded", a.title, f"#/assignments/{a.id}")
    audit("submission_graded", f"{a.title}: {s.student.university_no} = {value}")
    db.session.commit()
    return jsonify(_submission_json(s))


@api.get("/grades")
@require(STUDENT)
def my_grades():
    rows = Submission.query.join(Assignment).filter(
        Submission.student_id == g.user.id, Submission.status == "graded").order_by(Submission.graded_at.desc()).all()
    return jsonify(items=[{**_assignment_json(s.assignment), "grade": float(s.grade), "feedback": s.feedback,
                           "graded_at": iso(s.graded_at)} for s in rows])
