from datetime import datetime, timedelta, timezone

import pytest

from conftest import PDF, Client


def when(days):
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def new_assignment(doctor, course, **over):
    data = {"title": "واجب اختبار", "instructions": "نص", "due_at": when(3), "max_grade": 10, "allow_late": False, **over}
    r = doctor.call("POST", f"/courses/{course}/assignments", data)
    assert r.status_code == 201, r.json
    return r.json["id"]


def test_demo_data_has_more_than_50_records(app):
    assert app.seed_total >= 50


def test_health(anyone):
    assert anyone.http.get("/healthz").json == {"status": "ok", "database": "ok"}


@pytest.mark.parametrize("who", ["admin", "doctor", "student"])
def test_every_page_answers_for_every_role(who, request, cid):
    client = request.getfixturevalue(who)
    course = cid["CLD301"]
    paths = ["/dashboard", "/courses", f"/courses/{course}", f"/courses/{course}/lectures",
             f"/courses/{course}/assignments", "/announcements", f"/announcements?course={course}",
             "/notifications", "/notifications/unread"]
    paths += {"admin": ["/users", "/instructors", "/admin/system", "/admin/audit", f"/courses/{course}/students"],
              "doctor": [f"/courses/{course}/students"], "student": ["/grades"]}[who]
    for path in paths:
        assert client.get(path).status_code == 200, path


def test_course_life_cycle(admin):
    teacher = admin.get("/instructors").json["items"][0]["id"]
    data = {"code": "tst100", "title_ar": "مساق", "title_en": "Course", "instructor_id": teacher, "active": True}
    r = admin.call("POST", "/courses", data)
    assert r.status_code == 201 and r.json["code"] == "TST100"
    course = r.json["id"]
    assert admin.call("POST", "/courses", data).json["error"] == "duplicate_course"
    assert admin.call("PUT", f"/courses/{course}", {**data, "title_en": "Renamed"}).json["title_en"] == "Renamed"
    r = admin.call("POST", f"/courses/{course}/students", {"numbers": "120230001، 120230002 999"})
    assert r.json == {"added": 2, "not_found": ["999"]}
    sid = admin.get(f"/courses/{course}/students").json["items"][0]["id"]
    assert admin.call("DELETE", f"/courses/{course}/students/{sid}").status_code == 200
    assert admin.call("DELETE", f"/courses/{course}").status_code == 200
    assert admin.get(f"/courses/{course}").status_code == 404


def test_lecture_upload_read_replace_delete(doctor, student, cid):
    course = cid["CLD301"]
    before = student.get("/notifications/unread").json["unread"]
    r = doctor.call("POST", f"/courses/{course}/lectures", {"title": "محاضرة", "week": "4"}, files={"file": ("محاضرة 4.pdf", PDF)})
    assert r.status_code == 201, r.json
    lecture, file = r.json["id"], r.json["file"]
    assert file["name"] == "محاضرة 4.pdf"
    assert student.get("/notifications/unread").json["unread"] == before + 1
    r = student.get(f"/files/{file['id']}")
    assert r.data == PDF and r.mimetype == "application/pdf"
    assert "attachment" in student.get(f"/files/{file['id']}?download=1").headers["Content-Disposition"]
    part = student.get(f"/files/{file['id']}", headers={"Range": "bytes=0-4"})  # resume a cut download
    assert part.status_code == 206 and part.data == b"%PDF-"
    assert student.get(f"/files/{file['id']}", headers={"If-None-Match": r.headers["ETag"]}).status_code == 304
    r = doctor.call("PUT", f"/lectures/{lecture}", {"title": "معدلة", "week": "5"}, files={"file": ("b.pdf", PDF + b"\n%%EOF")})
    assert r.json["title"] == "معدلة" and r.json["file"]["id"] != file["id"]
    assert student.get(f"/files/{file['id']}").status_code == 404  # the replaced file is gone
    assert doctor.call("DELETE", f"/lectures/{lecture}").status_code == 200
    assert student.get(f"/files/{r.json['file']['id']}").status_code == 404


def test_draft_submit_grade(doctor, student, classmate, cid):
    aid = new_assignment(doctor, cid["CLD301"])
    assert student.call("PUT", f"/assignments/{aid}/draft", {"answer_text": "مسودة"}).json["status"] == "draft"
    assert student.get(f"/assignments/{aid}").json["submission"]["answer_text"] == "مسودة"
    rows = doctor.get(f"/assignments/{aid}/submissions").json["items"]
    assert all(r["submission"] is None for r in rows)  # a draft is private
    assert student.call("POST", f"/assignments/{aid}/submission", {"answer_text": " "}).json["error"] == "empty_answer"
    r = student.call("POST", f"/assignments/{aid}/submission", {"answer_text": "الحل"}, files={"file": ("حل.pdf", PDF)})
    assert r.status_code == 201 and r.json["status"] == "submitted" and not r.json["late"]
    file = r.json["file"]["id"]
    assert student.call("PUT", f"/assignments/{aid}/draft", {"answer_text": "x"}).json["error"] == "already_submitted"
    r = student.call("POST", f"/assignments/{aid}/submission", {"answer_text": "الحل المعدل"})
    assert r.json["file"]["id"] == file  # resubmitting text keeps the attached PDF
    sid = r.json["id"]
    assert doctor.get(f"/files/{file}").status_code == 200
    for bad in ("11", "-1", "NaN", "abc", "", None, "1e999"):
        assert doctor.call("PUT", f"/submissions/{sid}/grade", {"grade": bad}).json["error"] == "invalid_grade", bad
    r = doctor.call("PUT", f"/submissions/{sid}/grade", {"grade": "8.5", "feedback": "أحسنت"})
    assert r.json["grade"] == 8.5
    assert student.call("POST", f"/assignments/{aid}/submission", {"answer_text": "y"}).json["error"] == "already_graded"
    mine = student.get("/grades").json["items"]
    assert any(g["id"] == aid and g["grade"] == 8.5 and g["feedback"] == "أحسنت" for g in mine)
    assert not any(g["id"] == aid for g in classmate.get("/grades").json["items"])
    r = doctor.call("PUT", f"/assignments/{aid}", {"title": "t", "due_at": when(3), "max_grade": 5})
    assert r.json["error"] == "max_below_grades"
    assert doctor.call("DELETE", f"/assignments/{aid}").status_code == 200
    assert student.get(f"/files/{file}").status_code == 404


def test_deadline_and_late_work(doctor, student, cid):
    course = cid["CLD301"]
    assert doctor.call("POST", f"/courses/{course}/assignments",
                       {"title": "t", "due_at": when(-1), "max_grade": 5}).json["error"] == "due_in_past"
    for allow, status in ((False, 409), (True, 201)):
        aid = new_assignment(doctor, course)
        doctor.call("PUT", f"/assignments/{aid}", {"title": "t", "due_at": when(-1), "max_grade": 5, "allow_late": allow})
        r = student.call("POST", f"/assignments/{aid}/submission", {"answer_text": "x"})
        assert r.status_code == status
        if allow:
            assert r.json["late"] is True
        doctor.call("DELETE", f"/assignments/{aid}")


def test_announcements(admin, doctor, student, outsider, cid):
    r = doctor.call("POST", "/announcements", {"course_id": cid["DBS202"], "title": "للمساق", "body": "نص"})
    course_news = r.json["id"]
    uni_news = admin.call("POST", "/announcements", {"title": "للجامعة", "body": "نص"}).json["id"]
    ids = lambda c: [a["id"] for a in c.get("/announcements").json["items"]]  # noqa: E731
    assert course_news in ids(student) and course_news not in ids(outsider)
    assert uni_news in ids(outsider)
    assert doctor.call("PUT", f"/announcements/{course_news}", {"title": "جديد", "body": "ن"}).json["title"] == "جديد"
    assert doctor.call("DELETE", f"/announcements/{uni_news}").status_code == 403
    assert admin.call("DELETE", f"/announcements/{uni_news}").status_code == 200
    assert doctor.call("DELETE", f"/announcements/{course_news}").status_code == 200


def test_notifications_read_and_delete(student, classmate):
    items = student.get("/notifications").json["items"]
    assert classmate.call("DELETE", f"/notifications/{items[0]['id']}").status_code == 404
    assert student.call("DELETE", f"/notifications/{items[0]['id']}").status_code == 200
    assert student.call("PUT", "/notifications/read").json == {"unread": 0}
    assert student.get("/notifications/unread").json["unread"] == 0


def test_user_management(app, admin):
    data = {"role": "student", "name_ar": "طالب", "name_en": "New", "email": "New@darsak.example",
            "university_no": "777", "password": "Start-2026"}
    r = admin.call("POST", "/users", data)
    assert r.status_code == 201 and r.json["email"] == "new@darsak.example"
    uid = r.json["id"]
    assert admin.call("POST", "/users", data).json["error"] == "duplicate_user"
    assert admin.call("POST", "/users", {**data, "email": "z@z.zz", "university_no": "1", "password": "short"}).json["error"] == "weak_password"
    new = Client(app, "new@darsak.example", "Start-2026")
    assert new.get("/courses").json["items"] == []
    admin.call("PUT", f"/users/{uid}", {**data, "active": False})
    assert new.get("/courses").status_code == 401  # disabling ends the open session at once
    assert admin.call("DELETE", f"/users/{uid}").status_code == 200
    assert admin.call("DELETE", f"/users/{admin.user['id']}").json["error"] == "cannot_change_self"
    owner = admin.get("/users?q=doctor@darsak").json["items"][0]["id"]
    assert admin.call("DELETE", f"/users/{owner}").json["error"] == "user_has_records"


def test_password_change_signs_out_other_devices(app):
    a, b = Client(app, "student9@darsak.example"), Client(app, "student9@darsak.example")
    assert a.call("PUT", "/me/password", {"current_password": "no", "password": "Changed-2026"}).json["error"] == "wrong_password"
    r = a.call("PUT", "/me/password", {"current_password": "Demo-test-2026", "password": "Changed-2026"})
    a.csrf = r.json["csrf"]
    assert a.get("/courses").status_code == 200 and b.get("/courses").status_code == 401
    assert Client(app, "student9@darsak.example", "Changed-2026").user


def test_unchanged_page_costs_nothing(student):
    first = student.get("/courses")
    again = student.get("/courses", headers={"If-None-Match": first.headers["ETag"]})
    assert again.status_code == 304 and again.data == b""
