"""Backup and restore without shell access (Render's free plan has none)."""
import hashlib
import json
import tempfile
import zipfile
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, insert, select, text

from .models import Setting, StoredFile, db, now

FORMAT = "darsak-wasel-backup-1"
SKIP = {"login_attempts", "settings"}
MAX_JSON = 64 * 1024 * 1024
MAX_FILE = 64 * 1024 * 1024


class BackupError(Exception):
    pass


def _tables():
    return [t for t in db.metadata.sorted_tables if t.name not in SKIP]


def _encode(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    return value


def create_backup():
    """Returns a temporary ZIP file; PDFs are copied one by one to keep memory low."""
    out = tempfile.TemporaryFile()
    tables = {}
    for table in _tables():
        columns = [c for c in table.columns if c.name != "data"]
        rows = db.session.execute(select(*columns).order_by(*table.primary_key)).mappings()
        tables[table.name] = [{k: _encode(v) for k, v in row.items()} for row in rows]
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("data.json", json.dumps({"format": FORMAT, "created_at": now().isoformat(),
                                                  "tables": tables}, ensure_ascii=False), zipfile.ZIP_DEFLATED)
        for row in tables["files"]:
            data = db.session.scalar(select(StoredFile.__table__.c.data).where(StoredFile.id == row["id"]))
            archive.writestr(f"files/{row['id']}.pdf", data, zipfile.ZIP_STORED)
    out.seek(0)
    return out


def _decode(column, value):
    if value is None:
        return None
    if isinstance(column.type, DateTime):
        return datetime.fromisoformat(value)
    if isinstance(column.type, Numeric) and not isinstance(value, int):
        return Decimal(value)
    return value


def _read(archive, name, limit):
    info = archive.getinfo(name)
    if info.file_size > limit:
        raise BackupError(f"{name} is too large")
    return archive.read(info)


def restore_backup(stream):
    try:
        with zipfile.ZipFile(stream) as archive:
            content = json.loads(_read(archive, "data.json", MAX_JSON))
            if content.get("format") != FORMAT:
                raise BackupError("unknown format")
            tables = content["tables"]
            if not any(u["role"] == "admin" and u["active"] for u in tables["users"]):
                raise BackupError("no active admin inside the backup")
            names = ", ".join(f'"{t.name}"' for t in _tables())
            db.session.execute(text(f"TRUNCATE {names} CASCADE"))  # names come from our own models
            for table in _tables():
                columns = {c.name: c for c in table.columns}
                for row in tables[table.name]:
                    values = {k: _decode(columns[k], v) for k, v in row.items()}  # unknown column -> KeyError
                    if table.name == "files":
                        data = _read(archive, f"files/{row['id']}.pdf", MAX_FILE)
                        if hashlib.sha256(data).hexdigest() != row["sha256"]:
                            raise BackupError("damaged PDF")
                        values["data"] = data
                    if table.name == "users":
                        values["session_version"] += 1  # old sessions must not survive a restore
                    db.session.execute(insert(table).values(values))
                if "id" in columns and table.name != "files":
                    db.session.execute(text(
                        f"SELECT setval(pg_get_serial_sequence('{table.name}', 'id'), "
                        f"(SELECT COALESCE(MAX(id), 1) FROM {table.name}))"))
        db.session.merge(Setting(key="restored_at", value=now().isoformat()))
        db.session.commit()
    except BackupError:
        raise
    except Exception as err:  # broken ZIP, missing table, wrong types, constraint errors...
        raise BackupError(repr(err)[:300]) from err
