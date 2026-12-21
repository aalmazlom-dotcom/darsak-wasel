from flask import g, jsonify
from sqlalchemy import func, select, union_all
from sqlalchemy.exc import IntegrityError

from ..errors import ApiError
from ..models import (ADMIN, INSTRUCTOR, Announcement, Assignment, Course, Enrollment, Lecture, StoredFile, Submission,
                      User, db)
from ..security import audit, require
from ..services import (body, bool_field, course_json, course_student_ids, delete_files, file_json, get_or_404,
                        int_field, iso, notify, open_course, store_pdf, teach_course, text_field, visible_courses)
from . import api


def _counts(model, ids):
    rows = db.session.execute(select(model.course_id, func.count()).where(model.course_id.in_(ids))
                              .group_by(model.course_id))
    return dict(rows.all())


@api.get("/courses")
@require()
def list_courses():
    courses = visible_courses().order_by(Course.code).all()
    ids = [c.id for c in courses]
    lectures, assignments, students = (_counts(m, ids) for m in (Lecture, Assignment, Enrollment))
    return jsonify(items=[course_json(c, lectures=lectures.get(c.id, 0), assignments=assignments.get(c.id, 0),
                                      students=students.get(c.id, 0)) for c in courses])


def _fill(course, data):
    course.code = text_field(data, "code", 20).upper()
    course.title_ar, course.title_en = text_field(data, "title_ar", 160), text_field(data, "title_en", 160)
    course.description = text_field(data, "description", 3000, required=False)
    course.semester = text_field(data, "semester", 40, required=False)
    course.active = bool_field(data, "active", True)
    teacher = get_or_404(User, int_field(data, "instructor_id", 1, 2 ** 31 - 1))
    if teacher.role != INSTRUCTOR:
        raise ApiError("invalid_field", 400, "instructor_id")
    course.instructor = teacher


def _save():
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ApiError("duplicate_course", 409, "code") from None


@api.post("/courses")
@require(ADMIN)
def create_course():
    course = Course()
    _fill(course, body())
    db.session.add(course)
    audit("course_created", course.code)
    _save()
    return jsonify(course_json(course)), 201


@api.get("/courses/<int:course_id>")
@require()
def get_course(course_id):
    return jsonify(course_json(open_course(course_id)))


@api.put("/courses/<int:course_id>")
@require(ADMIN)
def update_course(course_id):
    course, data = get_or_404(Course, course_id), body()
    with db.session.no_autoflush:
        _fill(course, data)
    audit("course_updated", course.code)
    _save()
    return jsonify(course_json(course))


@api.delete("/courses/<int:course_id>")
@require(ADMIN)
def delete_course(course_id):
    course = get_or_404(Course, course_id)
    files = db.session.scalars(
        union_all(select(Lecture.file_id).where(Lecture.course_id == course.id),
                  select(Assignment.file_id).where(Assignment.course_id == course.id),
                  select(Submission.file_id).join(Assignment, Assignment.id == Submission.assignment_id)
                  .where(Assignment.course_id == course.id))).all()
    audit("course_deleted", course.code)
    db.session.delete(course)
    delete_files(files)
    db.session.commit()
    return jsonify(ok=True)


# ---------- lectures ----------
def _lecture_json(lecture):
    return {"id": lecture.id, "course_id": lecture.course_id, "title": lecture.title, "week": lecture.week,
            "description": lecture.description, "file": file_json(lecture.file), "created_at": iso(lecture.created_at)}


def _my_lecture(lecture_id):
    lecture = get_or_404(Lecture, lecture_id)
    teach_course(lecture.course_id)
    return lecture


@api.get("/courses/<int:course_id>/lectures")
@require()
def list_lectures(course_id):
    open_course(course_id)
    rows = Lecture.query.filter_by(course_id=course_id).order_by(Lecture.week, Lecture.id).all()
    return jsonify(items=[_lecture_json(x) for x in rows])


@api.post("/courses/<int:course_id>/lectures")
@require(INSTRUCTOR)
def create_lecture(course_id):
    course, data = teach_course(course_id), body()
    lecture = Lecture(course_id=course.id, title=text_field(data, "title", 200),
                      description=text_field(data, "description", 3000, required=False),
                      week=int_field(data, "week", 1, 30), file=store_pdf())
    db.session.add(lecture)
    if course.active:
        notify(course_student_ids(course.id), "new_lecture", lecture.title, f"#/courses/{course.id}/lectures")
    audit("lecture_created", f"{course.code}: {lecture.title}")
    db.session.commit()
    return jsonify(_lecture_json(lecture)), 201


@api.put("/lectures/<int:lecture_id>")
@require(INSTRUCTOR)
def update_lecture(lecture_id):
    lecture, data = _my_lecture(lecture_id), body()
    lecture.title = text_field(data, "title", 200)
    lecture.description = text_field(data, "description", 3000, required=False)
    lecture.week = int_field(data, "week", 1, 30)
    replacement = store_pdf(required=False)
    if replacement:
        old, lecture.file = lecture.file_id, replacement
        delete_files([old])
    audit("lecture_updated", lecture.title)
    db.session.commit()
    return jsonify(_lecture_json(lecture))


@api.delete("/lectures/<int:lecture_id>")
@require(INSTRUCTOR)
def delete_lecture(lecture_id):
    lecture = _my_lecture(lecture_id)
    audit("lecture_deleted", lecture.title)
    file_id = lecture.file_id
    db.session.delete(lecture)
    delete_files([file_id])
    db.session.commit()
    return jsonify(ok=True)


# ---------- home page ----------
@api.get("/dashboard")
@require()
def dashboard():
    from .announcements import announcement_json, visible_announcements
    from .assignments import assignment_list
    ids = [c.id for c in visible_courses().with_entities(Course.id)]
    latest = visible_announcements().order_by(Announcement.created_at.desc()).limit(3).all()
    data = {"announcements": [announcement_json(a) for a in latest]}

    if g.user.role == ADMIN:
        roles = dict(db.session.execute(select(User.role, func.count()).group_by(User.role)).all())
        data["stats"] = {"students": roles.get("student", 0), "instructors": roles.get("instructor", 0),
                         "courses": len(ids), "files": db.session.query(func.count(StoredFile.id)).scalar()}
        return jsonify(data)

    items = assignment_list(ids)
    if g.user.role == INSTRUCTOR:
        waiting = [a for a in items if a["to_grade"]]
        students = db.session.query(func.count(func.distinct(Enrollment.student_id))) \
            .filter(Enrollment.course_id.in_(ids)).scalar()
        data["stats"] = {"courses": len(ids), "students": students, "to_grade": sum(a["to_grade"] for a in waiting)}
        data["assignments"] = waiting[:6]
    else:
        todo = [a for a in items if a["open"] and a["my_status"] in (None, "draft")]
        recent = Lecture.query.filter(Lecture.course_id.in_(ids)).order_by(Lecture.created_at.desc()).limit(4).all()
        graded = [a for a in items if a["my_status"] == "graded"]
        data["stats"] = {"courses": len(ids), "to_submit": len(todo), "graded": len(graded)}
        data["assignments"] = todo[:6]
        data["lectures"] = [{**_lecture_json(x), "code": x.course.code} for x in recent]
    return jsonify(data)
