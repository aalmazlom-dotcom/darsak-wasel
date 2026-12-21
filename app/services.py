"""Helpers shared by the API modules: input checks, PDF storage, notifications, access rules."""
import hashlib
import re
from datetime import datetime, timezone

from flask import current_app, g, request
from sqlalchemy import insert, select

from .errors import ApiError
from .models import (INSTRUCTOR, STUDENT, Assignment, Course, Enrollment, Lecture,
                     Notification, StoredFile, Submission, db)

MAX_ID = 2 ** 31 - 1


# ---------- reading input ----------
def body():
    """JSON object, or form fields when a PDF is attached."""
    if request.mimetype == "multipart/form-data":
        return request.form
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("bad_request")
    return data


def text_field(data, key, limit, required=True):
    value = data.get(key, "")
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ApiError("invalid_field", 400, key)
    value = value.replace("\x00", "").replace("\r\n", "\n").strip()
    if required and not value:
        raise ApiError("required_field", 400, key)
    if len(value) > limit:
        raise ApiError("too_long", 400, key)
    return value


def int_field(data, key, low, high):
    value = data.get(key)
    try:
        if isinstance(value, (bool, float)):
            raise ValueError
        value = int(value)
    except (TypeError, ValueError):
        raise ApiError("invalid_field", 400, key) from None
    if not low <= value <= high:
        raise ApiError("invalid_field", 400, key)
    return value


def bool_field(data, key, default=False):
    value = data.get(key, default)
    return value is True or value in ("true", "1", "on")


def date_field(data, key):
    try:
        value = datetime.fromisoformat(str(data.get(key, "")).replace("Z", "+00:00"))
        if value.tzinfo is None or not 2000 < value.year < 2200:
            raise ValueError
        return value.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise ApiError("invalid_date", 400, key) from None


def get_or_404(model, item_id):
    item = db.session.get(model, item_id) if not isinstance(item_id, int) or item_id <= MAX_ID else None
    if item is None:
        raise ApiError("not_found", 404)
    return item


def iso(value):
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if value else None


# ---------- access rules ----------
def visible_courses():
    """Query of the courses the current user may open."""
    query = Course.query
    if g.user.role == INSTRUCTOR:
        return query.filter(Course.instructor_id == g.user.id)
    if g.user.role == STUDENT:
        mine = select(Enrollment.course_id).where(Enrollment.student_id == g.user.id)
        return query.filter(Course.active.is_(True), Course.id.in_(mine))
    return query


def open_course(course_id):
    """The course, or 404 - we do not reveal that a hidden course exists."""
    course = visible_courses().filter(Course.id == course_id).first() if course_id <= MAX_ID else None
    if course is None:
        raise ApiError("not_found", 404)
    return course


def teach_course(course_id):
    """Only the instructor of the course may change its content."""
    course = open_course(course_id)
    if g.user.role != INSTRUCTOR:
        raise ApiError("forbidden", 403)
    return course


def open_assignment(assignment_id):
    assignment = get_or_404(Assignment, assignment_id)
    open_course(assignment.course_id)
    return assignment


def can_read_file(file_id):
    """A PDF is readable only through the lecture, assignment or submission that owns it."""
    lecture = Lecture.query.filter_by(file_id=file_id).first()
    owner = lecture or Assignment.query.filter_by(file_id=file_id).first()
    if owner:
        return visible_courses().filter(Course.id == owner.course_id).first() is not None
    sub = Submission.query.filter_by(file_id=file_id).first()
    if sub is None:
        return False
    return sub.student_id == g.user.id or sub.assignment.course.instructor_id == g.user.id


# ---------- PDF storage ----------
def store_pdf(required=True):
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        if required:
            raise ApiError("required_field", 400, "file")
        return None
    limit = current_app.config["MAX_PDF_BYTES"]
    data = upload.stream.read(limit + 1)
    if len(data) > limit:
        raise ApiError("file_too_large", 413, "file")
    # Check the content, not just the extension the visitor chose.
    looks_like_pdf = data.startswith(b"%PDF-") and b"%%EOF" in data[-2048:]
    if not upload.filename.lower().endswith(".pdf") or not looks_like_pdf:
        raise ApiError("not_a_pdf", 400, "file")
    if b"/JavaScript" in data or b"/Launch" in data:
        raise ApiError("unsafe_pdf", 400, "file")
    stem = re.sub(r"[^\w\s.\-()]+", "_", re.split(r"[\\/]", upload.filename)[-1][:-4]).strip(" .")
    stored = StoredFile(name=(stem[:150] or "document") + ".pdf", size=len(data),
                        sha256=hashlib.sha256(data).hexdigest(), data=data, owner_id=g.user.id)
    db.session.add(stored)
    db.session.flush()
    return stored


def delete_files(ids):
    ids = [i for i in ids if i]
    if ids:
        db.session.flush()
        StoredFile.query.filter(StoredFile.id.in_(ids)).delete(synchronize_session=False)


def file_json(stored):
    return {"id": stored.id, "name": stored.name, "size": stored.size} if stored else None


# ---------- notifications ----------
def notify(user_ids, kind, title, link):
    rows = [{"user_id": uid, "kind": kind, "title": title[:200], "link": link} for uid in set(user_ids)]
    if rows:
        db.session.execute(insert(Notification), rows)


def course_student_ids(course_id):
    return db.session.scalars(select(Enrollment.student_id).where(Enrollment.course_id == course_id)).all()


# ---------- JSON shapes ----------
def user_json(user, private=False):
    data = {"id": user.id, "name_ar": user.name_ar, "name_en": user.name_en, "role": user.role}
    if private:
        data.update(email=user.email, university_no=user.university_no, active=user.active,
                    last_login_at=iso(user.last_login_at))
    return data


def course_json(course, **extra):
    return {"id": course.id, "code": course.code, "title_ar": course.title_ar, "title_en": course.title_en,
            "description": course.description, "semester": course.semester, "active": course.active,
            "instructor": user_json(course.instructor), **extra}
