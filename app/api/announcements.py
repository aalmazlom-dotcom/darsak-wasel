from flask import g, jsonify, request
from sqlalchemy import or_

from ..errors import ApiError
from ..models import ADMIN, INSTRUCTOR, Announcement, Course, User, db
from ..security import audit, require
from ..services import (body, course_student_ids, get_or_404, int_field, iso, notify, teach_course, text_field,
                        user_json, visible_courses)
from . import api


def announcement_json(a):
    c = a.course
    return {"id": a.id, "title": a.title, "body": a.body, "created_at": iso(a.created_at),
            "course": {"id": c.id, "code": c.code, "title_ar": c.title_ar, "title_en": c.title_en} if c else None,
            "author": user_json(a.author) if a.author else None, "mine": _may_edit(a)}


def _may_edit(a):
    if a.course_id is None:
        return g.user.role == ADMIN
    return g.user.role == ADMIN or a.course.instructor_id == g.user.id


def visible_announcements():
    ids = visible_courses().with_entities(Course.id)
    return Announcement.query.filter(or_(Announcement.course_id.is_(None), Announcement.course_id.in_(ids)))


@api.get("/announcements")
@require()
def list_announcements():
    query = visible_announcements()
    course_id = request.args.get("course", type=int)
    if course_id is not None:
        query = query.filter(Announcement.course_id == course_id)
    rows = query.order_by(Announcement.created_at.desc()).limit(50).all()
    return jsonify(items=[announcement_json(a) for a in rows])


@api.post("/announcements")
@require(ADMIN, INSTRUCTOR)
def create_announcement():
    """Admins write to the whole university, instructors to one of their courses."""
    data = body()
    a = Announcement(author_id=g.user.id, title=text_field(data, "title", 200), body=text_field(data, "body", 5000))
    if g.user.role == INSTRUCTOR:
        course = teach_course(int_field(data, "course_id", 1, 2 ** 31 - 1))
        a.course_id = course.id
        targets, link = course_student_ids(course.id) if course.active else [], f"#/courses/{course.id}/announcements"
    else:
        rows = User.query.with_entities(User.id).filter(User.active, User.id != g.user.id)
        targets, link = [r.id for r in rows], "#/announcements"
    db.session.add(a)
    notify(targets, "announcement", a.title, link)
    audit("announcement_created", a.title)
    db.session.commit()
    return jsonify(announcement_json(a)), 201


def _editable(announcement_id):
    a = get_or_404(Announcement, announcement_id)
    if not _may_edit(a):
        raise ApiError("forbidden", 403)
    return a


@api.put("/announcements/<int:announcement_id>")
@require(ADMIN, INSTRUCTOR)
def update_announcement(announcement_id):
    a, data = _editable(announcement_id), body()
    a.title, a.body = text_field(data, "title", 200), text_field(data, "body", 5000)
    audit("announcement_updated", a.title)
    db.session.commit()
    return jsonify(announcement_json(a))


@api.delete("/announcements/<int:announcement_id>")
@require(ADMIN, INSTRUCTOR)
def delete_announcement(announcement_id):
    a = _editable(announcement_id)
    audit("announcement_deleted", a.title)
    db.session.delete(a)
    db.session.commit()
    return jsonify(ok=True)
