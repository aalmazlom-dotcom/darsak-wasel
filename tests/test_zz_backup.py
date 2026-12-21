"""Runs last because a restore replaces the whole database."""
import io
import json
import zipfile

from conftest import ADMIN_PW, Client


def snapshot(app):
    a, d, s = Client(app, "admin@darsak.example", ADMIN_PW), Client(app, "doctor@darsak.example"), Client(app, "student@darsak.example")
    lectures = [x for c in d.get("/courses").json["items"] for x in d.get(f"/courses/{c['id']}/lectures").json["items"]]
    return (a.get("/courses").json, lectures, s.get("/grades").json, s.get(f"/files/{lectures[0]['file']['id']}").data)


def restore(client, data, password=ADMIN_PW):
    return client.call("POST", "/admin/restore", {"password": password}, files={"file": ("b.zip", data)})


def test_backup_and_restore_round_trip(app):
    before = snapshot(app)
    admin = Client(app, "admin@darsak.example", ADMIN_PW)
    backup = admin.call("POST", "/admin/backup", {"password": ADMIN_PW}).data

    # damaged or foreign files change nothing
    broken = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(backup)) as source, zipfile.ZipFile(broken, "w") as target:
        content = json.loads(source.read("data.json"))
        content["tables"]["grades_hack"] = []
        content["tables"]["users"][0]["unknown_column"] = 1
        target.writestr("data.json", json.dumps(content))
    for bad in (b"not a zip", backup[:2000], broken.getvalue()):
        assert restore(admin, bad).json["error"] == "invalid_backup"
    assert restore(admin, backup, "wrong").json["error"] == "wrong_password"
    assert snapshot(app) == before

    # lose data, then bring it back
    doctor = Client(app, "doctor@darsak.example")
    for course in admin.get("/courses").json["items"]:
        assert admin.call("DELETE", f"/courses/{course['id']}").status_code == 200
    assert admin.get("/admin/system").json["files"] == 0
    assert restore(admin, backup).json == {"ok": True}
    assert admin.get("/courses").status_code == doctor.get("/courses").status_code == 401  # old sessions ended
    assert snapshot(app) == before

    # new rows still get free ids after a restore
    doctor = Client(app, "doctor@darsak.example")
    course = doctor.get("/courses").json["items"][0]["id"]
    assert doctor.call("POST", "/announcements", {"course_id": course, "title": "بعد الاستعادة", "body": "ن"}).status_code == 201
