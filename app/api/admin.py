from datetime import datetime, timedelta

from flask import current_app, g, jsonify, request, send_file, session
from sqlalchemy import func, text
from werkzeug.security import check_password_hash

from ..backup import BackupError, create_backup, restore_backup
from ..errors import ApiError
from ..models import ADMIN, AuditLog, LoginAttempt, Setting, StoredFile, db, now
from ..security import audit, require
from ..services import iso
from . import api


def _confirm_password(value):
    if not check_password_hash(g.user.password_hash, str(value or "")[:128]):
        raise ApiError("wrong_password", 400, "password")


@api.get("/admin/system")
@require(ADMIN)
def system_status():
    """Monitoring page: storage, failed logins, last backup and the free-plan expiry date."""
    settings = {s.key: s.value for s in Setting.query}
    host = db.engine.url.host or ""
    on_render_db = host.startswith("dpg-")
    installed = datetime.fromisoformat(settings["installed_at"])
    return jsonify(
        database_bytes=db.session.scalar(text("SELECT pg_database_size(current_database())")),
        database_limit=current_app.config["DATABASE_LIMIT_BYTES"],
        files=db.session.query(func.count(StoredFile.id)).scalar(),
        files_bytes=int(db.session.query(func.coalesce(func.sum(StoredFile.size), 0)).scalar()),
        failed_logins_24h=LoginAttempt.query.filter(LoginAttempt.created_at > now() - timedelta(days=1)).count(),
        installed_at=iso(installed),
        last_backup_at=settings.get("last_backup_at"),
        render_database=on_render_db,
        free_database_expires_at=iso(installed + timedelta(days=30)) if on_render_db else None)


@api.get("/admin/audit")
@require(ADMIN)
def audit_log():
    rows = AuditLog.query.order_by(AuditLog.id.desc()).limit(100).all()
    return jsonify(items=[{"id": r.id, "action": r.action, "detail": r.detail, "ip": r.ip,
                           "user": r.user.email if r.user else None, "created_at": iso(r.created_at)} for r in rows])


@api.post("/admin/backup")
@require(ADMIN)
def download_backup():
    """One ZIP with every table and every PDF. Asks for the password again."""
    _confirm_password((request.get_json(silent=True) or {}).get("password"))
    stamp = now()
    db.session.merge(Setting(key="last_backup_at", value=iso(stamp)))
    audit("backup_downloaded")
    db.session.commit()
    return send_file(create_backup(), mimetype="application/zip", as_attachment=True, max_age=0,
                     download_name=f"darsak-wasel-backup-{stamp:%Y%m%d-%H%M}.zip")


@api.post("/admin/restore")
@require(ADMIN)
def upload_backup():
    """Replaces ALL data with the backup, in one transaction: it fully works or changes nothing."""
    request.max_content_length = current_app.config["MAX_RESTORE_BYTES"]
    _confirm_password(request.form.get("password"))
    upload = request.files.get("file")
    if upload is None:
        raise ApiError("required_field", 400, "file")
    try:
        restore_backup(upload.stream)
    except BackupError as err:
        db.session.rollback()
        current_app.logger.warning("restore rejected: %s", err)
        raise ApiError("invalid_backup", 400, "file") from None
    session.clear()  # accounts changed: everyone signs in again
    return jsonify(ok=True)
