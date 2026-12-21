import re

from flask import g, jsonify, request, session
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from ..errors import ApiError
from ..models import ADMIN, INSTRUCTOR, ROLES, STUDENT, Course, Enrollment, Submission, User, db
from ..security import audit, check_password_rules, hash_password, require
from ..services import body, bool_field, get_or_404, open_course, text_field, user_json
from . import api

PAGE = 25


@api.get("/users")
@require(ADMIN)
def list_users():
    query = User.query
    if request.args.get("role") in ROLES:
        query = query.filter_by(role=request.args["role"])
    term = request.args.get("q", "").strip()[:80]
    if term:
        fields = (User.name_ar, User.name_en, User.email, User.university_no)
        query = query.filter(or_(*(f.icontains(term, autoescape=True) for f in fields)))
    page = min(max(request.args.get("page", 1, int), 1), 10_000)
    total = query.count()
    rows = query.order_by(User.role, User.id).offset((page - 1) * PAGE).limit(PAGE).all()
    return jsonify(items=[user_json(u, private=True) for u in rows], total=total, page=page, page_size=PAGE)


def _fill(user, data):
    email = text_field(data, "email", 160).lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ApiError("invalid_field", 400, "email")
    number = text_field(data, "university_no", 20)
    if not re.fullmatch(r"[A-Za-z0-9\-]+", number):
        raise ApiError("invalid_field", 400, "university_no")
    user.email, user.university_no = email, number
    user.name_ar, user.name_en = text_field(data, "name_ar", 120), text_field(data, "name_en", 120)


def _save(field_error="duplicate_user"):
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ApiError(field_error, 409) from None


@api.post("/users")
@require(ADMIN)
def create_user():
    data = body()
    if data.get("role") not in ROLES:
        raise ApiError("invalid_field", 400, "role")
    user = User(role=data["role"], password_hash=hash_password(check_password_rules(data.get("password"))))
    _fill(user, data)
    audit("user_created", user.email)
    db.session.add(user)
    _save()
    return jsonify(user_json(user, private=True)), 201


@api.put("/users/<int:user_id>")
@require(ADMIN)
def update_user(user_id):
    """The role is fixed after creation, so grades and courses always keep a valid owner."""
    user, data = get_or_404(User, user_id), body()
    _fill(user, data)
    active = bool_field(data, "active", user.active)
    if user.id == g.user.id and not active:
        raise ApiError("cannot_change_self", 409)
    if active != user.active:
        user.active, user.session_version = active, user.session_version + 1
    if data.get("password"):
        user.password_hash = hash_password(check_password_rules(data["password"]))
        user.session_version += 1
    audit("user_updated", user.email)
    _save()
    if user.id == g.user.id:
        session["ver"] = user.session_version
    return jsonify(user_json(user, private=True))


@api.delete("/users/<int:user_id>")
@require(ADMIN)
def delete_user(user_id):
    user = get_or_404(User, user_id)
    if user.id == g.user.id:
        raise ApiError("cannot_change_self", 409)
    used = Course.query.filter_by(instructor_id=user.id).first() or \
        Submission.query.filter_by(student_id=user.id).first()
    if used:
        raise ApiError("user_has_records", 409)  # deactivate instead: academic records stay
    audit("user_deleted", user.email)
    db.session.delete(user)
    db.session.commit()
    return jsonify(ok=True)


@api.get("/instructors")
@require(ADMIN)
def list_instructors():
    rows = User.query.filter_by(role=INSTRUCTOR, active=True).order_by(User.name_en).all()
    return jsonify(items=[user_json(u) for u in rows])


# ---------- course members ----------
def _manageable(course_id):
    course = open_course(course_id)
    if g.user.role == STUDENT:
        raise ApiError("forbidden", 403)
    return course


@api.get("/courses/<int:course_id>/students")
@require(ADMIN, INSTRUCTOR)
def list_students(course_id):
    _manageable(course_id)
    rows = User.query.join(Enrollment, Enrollment.student_id == User.id) \
        .filter(Enrollment.course_id == course_id).order_by(User.name_en).all()
    return jsonify(items=[{**user_json(u), "university_no": u.university_no} for u in rows])


@api.post("/courses/<int:course_id>/students")
@require(ADMIN, INSTRUCTOR)
def add_students(course_id):
    """Enrol by university number; several numbers may be separated by spaces or commas."""
    course = _manageable(course_id)
    numbers = set(re.split(r"[\s,،;]+", text_field(body(), "numbers", 4000))) - {""}
    found = User.query.filter(User.university_no.in_(numbers), User.role == STUDENT, User.active).all()
    existing = {e.student_id for e in Enrollment.query.filter_by(course_id=course.id)}
    added = [u for u in found if u.id not in existing]
    db.session.add_all(Enrollment(course_id=course.id, student_id=u.id) for u in added)
    audit("students_enrolled", f"{course.code}: {len(added)}")
    _save("conflict")
    missing = sorted(numbers - {u.university_no for u in found})
    return jsonify(added=len(added), not_found=missing), 201


@api.delete("/courses/<int:course_id>/students/<int:student_id>")
@require(ADMIN, INSTRUCTOR)
def remove_student(course_id, student_id):
    course = _manageable(course_id)
    if not Enrollment.query.filter_by(course_id=course_id, student_id=student_id).delete():
        raise ApiError("not_found", 404)
    audit("student_removed", f"{course.code}: {student_id}")
    db.session.commit()
    return jsonify(ok=True)
