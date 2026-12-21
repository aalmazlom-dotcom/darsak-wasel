import re

import pytest

from app.models import User
from conftest import ADMIN_PW, PDF, Client

BASE = "/api/v1"


def all_routes(app):
    for rule in app.url_map.iter_rules():
        if rule.rule.startswith(BASE):
            path = re.sub(r"<[^>]+>", "1", rule.rule)[len(BASE):]
            for method in rule.methods - {"HEAD", "OPTIONS"}:
                yield method, path


def test_every_endpoint_requires_sign_in(app, anyone):
    checked = 0
    for method, path in all_routes(app):
        if path == "/session":
            continue
        assert anyone.call(method, path, {} if method != "GET" else None).status_code == 401, (method, path)
        checked += 1
    assert checked >= 35


def test_every_change_requires_csrf_token(app, admin):
    for method, path in all_routes(app):
        if method != "GET":
            for token in ("", "wrong", "é"):
                r = admin.http.open(BASE + path, method=method, json={}, headers={"X-CSRF-Token": token.encode().decode("latin-1")})
                assert (r.status_code, r.json["error"]) == (403, "csrf_failed"), (method, path)


def test_roles_are_enforced(admin, doctor, student, cid):
    c = cid["CLD301"]
    aid = doctor.get(f"/courses/{c}/assignments").json["items"][0]["id"]
    lid = doctor.get(f"/courses/{c}/lectures").json["items"][0]["id"]
    sub = next(r["submission"] for r in doctor.get(f"/assignments/{aid}/submissions").json["items"] if r["submission"])["id"]
    forbidden = {
        student: [("GET", "/users"), ("POST", "/users"), ("PUT", "/users/1"), ("DELETE", "/users/1"), ("GET", "/instructors"),
                  ("POST", "/courses"), ("PUT", f"/courses/{c}"), ("DELETE", f"/courses/{c}"),
                  ("GET", f"/courses/{c}/students"), ("POST", f"/courses/{c}/students"),
                  ("POST", f"/courses/{c}/lectures"), ("PUT", f"/lectures/{lid}"), ("DELETE", f"/lectures/{lid}"),
                  ("POST", f"/courses/{c}/assignments"), ("PUT", f"/assignments/{aid}"), ("DELETE", f"/assignments/{aid}"),
                  ("GET", f"/assignments/{aid}/submissions"), ("PUT", f"/submissions/{sub}/grade"),
                  ("POST", "/announcements"), ("GET", "/admin/system"), ("GET", "/admin/audit"),
                  ("POST", "/admin/backup"), ("POST", "/admin/restore")],
        doctor: [("GET", "/users"), ("POST", "/users"), ("POST", "/courses"), ("DELETE", f"/courses/{c}"),
                 ("GET", "/admin/system"), ("POST", "/admin/backup"), ("POST", "/admin/restore"), ("GET", "/grades"),
                 ("POST", f"/assignments/{aid}/submission")],
        # least privilege: even the administrator cannot read answers or change grades
        admin: [("GET", f"/assignments/{aid}/submissions"), ("PUT", f"/submissions/{sub}/grade"),
                ("POST", f"/courses/{c}/lectures"), ("POST", f"/assignments/{aid}/submission")],
    }
    for client, calls in forbidden.items():
        for method, path in calls:
            r = client.call(method, path, {} if method != "GET" else None)
            assert r.status_code == 403, (client.user["role"], method, path, r.status_code)


def test_objects_of_others_are_invisible(doctor, other_doctor, student, classmate, outsider, cid):
    db_course, cloud = cid["DBS202"], cid["CLD301"]
    lecture = student.get(f"/courses/{db_course}/lectures").json["items"][0]
    aid = student.get(f"/courses/{db_course}/assignments").json["items"][0]["id"]
    for client in (outsider, other_doctor):
        for path in (f"/courses/{db_course}", f"/courses/{db_course}/lectures", f"/assignments/{aid}", f"/files/{lecture['file']['id']}"):
            assert client.get(path).status_code == 404, path
        assert client.get("/files/not-a-real-id").status_code == 404
    assert outsider.call("POST", f"/assignments/{aid}/submission", {"answer_text": "x"}).status_code == 404
    assert other_doctor.call("DELETE", f"/lectures/{lecture['id']}").status_code == 404
    assert other_doctor.get(f"/assignments/{aid}/submissions").status_code == 404
    # A submitted PDF: owner and course instructor only
    file = sub = None
    for a in doctor.get(f"/courses/{cloud}/assignments").json["items"]:
        for row in doctor.get(f"/assignments/{a['id']}/submissions").json["items"]:
            if row["submission"] and row["submission"]["file"] and row["student"]["university_no"] == "120230002":
                file, sub = row["submission"]["file"]["id"], row["submission"]["id"]
    assert classmate.get(f"/files/{file}").status_code == doctor.get(f"/files/{file}").status_code == 200
    assert student.get(f"/files/{file}").status_code == other_doctor.get(f"/files/{file}").status_code == 404
    assert other_doctor.call("PUT", f"/submissions/{sub}/grade", {"grade": 1}).status_code == 404


def test_admin_cannot_open_submitted_files(admin, doctor, cid):
    for a in doctor.get(f"/courses/{cid['CLD301']}/assignments").json["items"]:
        for row in doctor.get(f"/assignments/{a['id']}/submissions").json["items"]:
            if row["submission"] and row["submission"]["file"]:
                assert admin.get(f"/files/{row['submission']['file']['id']}").status_code == 404
                return
    pytest.fail("no submitted file in the demo data")


SQLI = ["' OR '1'='1", "'; DROP TABLE users; --", "admin@darsak.example'--", "1) UNION SELECT password_hash FROM users--"]


@pytest.mark.parametrize("attack", SQLI)
def test_sql_injection(app, admin, anyone, attack):
    r = anyone.call("POST", "/session", {"email": attack, "password": attack})
    assert r.status_code in (401, 429)
    r = admin.http.get(BASE + "/users", query_string={"q": attack, "role": attack, "page": attack})
    assert r.status_code == 200 and r.json["total"] == 0
    assert admin.http.get(BASE + "/announcements", query_string={"course": attack}).status_code == 200
    with app.app_context():
        assert User.query.count() >= 16


def test_xss_text_is_data_and_policy_blocks_inline_scripts(doctor, cid):
    attack = "<script>alert(1)</script><img src=x onerror=alert(1)>"
    r = doctor.call("POST", "/announcements", {"course_id": cid["DBS202"], "title": attack, "body": attack})
    assert r.json["title"] == attack and r.mimetype == "application/json"
    doctor.call("DELETE", f"/announcements/{r.json['id']}")
    page = doctor.http.get("/")
    policy = page.headers["Content-Security-Policy"]
    assert "script-src 'self'" in policy and "unsafe" not in policy and "frame-ancestors 'none'" in policy
    assert not re.search(rb"<script(?![^>]*\bsrc=)", page.data)
    assert page.headers["X-Content-Type-Options"] == "nosniff"


@pytest.mark.parametrize("name,data,error", [
    ("a.pdf", b"<html><script>alert(1)</script></html>", "not_a_pdf"),
    ("a.html", PDF, "not_a_pdf"),
    ("a.pdf", b"", "not_a_pdf"),
    ("a.pdf", b"%PDF-1.4 cut off", "not_a_pdf"),
    ("a.pdf", PDF.replace(b"/Catalog", b"/Catalog/OpenAction<</S/JavaScript/JS(app.alert(1))>>"), "unsafe_pdf"),
    ("a.pdf", b"%PDF-" + b"0" * (10 * 1024 * 1024) + b"%%EOF", "file_too_large"),
    ("a.pdf", b"%PDF-" + b"0" * (12 * 1024 * 1024) + b"%%EOF", "file_too_large"),
])
def test_bad_uploads_are_rejected(doctor, cid, name, data, error):
    r = doctor.call("POST", f"/courses/{cid['CLD301']}/lectures", {"title": "x", "week": "1"}, files={"file": (name, data)})
    assert r.json["error"] == error


def test_dangerous_file_name_is_cleaned(doctor, cid):
    r = doctor.call("POST", f"/courses/{cid['CLD301']}/lectures", {"title": "x", "week": "1"},
                    files={"file": ('../../etc/<b onload=x>: a=b;.pdf', PDF)})
    assert not set(r.json["file"]["name"]) & set('/\\<>"\r\n:=')
    doctor.call("DELETE", f"/lectures/{r.json['id']}")


def test_passwords_are_hashed_and_never_returned(app, admin):
    with app.app_context():
        hashes = [u.password_hash for u in User.query]
    assert all(x.startswith("scrypt:") for x in hashes) and len(set(hashes)) == len(hashes)
    assert b"password" not in admin.get("/users").data


def test_login_is_rate_limited(app):
    client = Client(app)
    codes = [client.call("POST", "/session", {"email": "student11@darsak.example", "password": "wrong"}).status_code for _ in range(6)]
    assert codes == [401] * 5 + [429]
    right = client.call("POST", "/session", {"email": "student11@darsak.example", "password": "Demo-test-2026"})
    assert right.status_code == 429  # even the right password must wait
    assert Client(app, "student10@darsak.example").user  # other people are not affected


def test_bad_input_never_causes_a_server_error(admin, doctor, student, cid):
    c = cid["CLD301"]
    weird = [None, [], "x", {"title": 5}, {"title": None}, {"title": "a" * 500}, {"title": "a\x00b", "due_at": "nope"},
             {"title": "a", "due_at": "9999-12-31T23:59:59-12:00", "max_grade": "x"}, {"title": "a", "due_at": True, "max_grade": True}]
    for data in weird:
        for client, method, path in [(doctor, "POST", f"/courses/{c}/assignments"), (doctor, "POST", "/announcements"),
                                     (admin, "POST", "/users"), (admin, "POST", "/courses"), (student, "PUT", "/me/password"),
                                     (doctor, "POST", f"/courses/{c}/students"), (doctor, "POST", f"/courses/{c}/lectures")]:
            assert client.call(method, path, data).status_code in (400, 403, 404), (path, data)
    for path in ("/courses/99999999999999999999", "/assignments/99999999999999999999", "/files/" + "x" * 36, "/files/%00", "/nothing", "/users?page=-5"):
        assert admin.get(path).status_code in (200, 404), path


def test_production_https_and_cookie_settings(app):
    from app import create_app
    prod = create_app({"PRODUCTION": True, "SESSION_COOKIE_SECURE": True})
    http = prod.test_client()
    r = http.get("/", headers={"X-Forwarded-Proto": "http", "Host": "demo.onrender.com"})
    assert r.status_code == 308 and r.headers["Location"].startswith("https://demo.onrender.com")
    r = http.get("/api/v1/session", headers={"X-Forwarded-Proto": "https"})
    cookie = r.headers["Set-Cookie"]
    assert "Secure" in cookie and "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert "max-age=31536000" in r.headers["Strict-Transport-Security"]


def test_start_fails_without_a_strong_secret():
    from app import create_app
    with pytest.raises(RuntimeError):
        create_app({"SECRET_KEY": "short"})


def test_logout_clears_the_session(app):
    client = Client(app, "student8@darsak.example")
    r = client.call("DELETE", "/session")
    assert r.status_code == 200 and r.headers["Clear-Site-Data"] == '"cache"'
    assert client.get("/courses").status_code == 401


def test_backup_needs_the_password_again(admin):
    assert admin.call("POST", "/admin/backup", {"password": "wrong"}).json["error"] == "wrong_password"
    assert admin.call("POST", "/admin/backup", {"password": ADMIN_PW}).mimetype == "application/zip"
