from flask import g, jsonify

from ..errors import ApiError
from ..models import Notification, db
from ..security import require
from ..services import iso
from . import api


@api.get("/notifications")
@require()
def list_notifications():
    mine = Notification.query.filter_by(user_id=g.user.id)
    rows = mine.order_by(Notification.id.desc()).limit(40).all()
    return jsonify(unread=mine.filter_by(read=False).count(), items=[
        {"id": n.id, "kind": n.kind, "title": n.title, "link": n.link, "read": n.read,
         "created_at": iso(n.created_at)} for n in rows])


@api.get("/notifications/unread")
@require()
def unread_count():
    return jsonify(unread=Notification.query.filter_by(user_id=g.user.id, read=False).count())


@api.put("/notifications/read")
@require()
def mark_read():
    Notification.query.filter_by(user_id=g.user.id, read=False).update({"read": True})
    db.session.commit()
    return jsonify(unread=0)


@api.delete("/notifications/<int:notification_id>")
@require()
def delete_notification(notification_id):
    if not Notification.query.filter_by(id=notification_id, user_id=g.user.id).delete():
        raise ApiError("not_found", 404)
    db.session.commit()
    return jsonify(ok=True)
