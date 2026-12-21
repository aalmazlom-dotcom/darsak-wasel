"""Demo data. Every person is fictional and '.example' addresses cannot receive mail."""
import hashlib
from datetime import timedelta
from pathlib import Path

from app.models import (Announcement, Assignment, AuditLog, Course, Enrollment, Lecture, Notification, StoredFile,
                        Submission, User, db, now)
from app.security import check_password_rules, hash_password

PDFS = Path(__file__).parent / "pdfs"

INSTRUCTORS = [
    ("doctor", "2001", "د. سلمى الحداد", "Dr. Salma Haddad"),
    ("instructor2", "2002", "د. نادر السوسي", "Dr. Nader Sousi"),
    ("instructor3", "2003", "د. هالة النجار", "Dr. Hala Najjar"),
]
STUDENTS = [
    ("student", "120230001", "يوسف خليل", "Yousef Khalil"),
    ("student2", "120230002", "مريم عودة", "Mariam Odeh"),
    ("student3", "120230003", "أحمد شاهين", "Ahmad Shaheen"),
    ("student4", "120230004", "ليان بركات", "Layan Barakat"),
    ("student5", "120230005", "عمر زيدان", "Omar Zeidan"),
    ("student6", "120230006", "نور الأسعد", "Nour Al-Asaad"),
    ("student7", "120230007", "محمود قاسم", "Mahmoud Qasem"),
    ("student8", "120230008", "سارة منصور", "Sara Mansour"),
    ("student9", "120230009", "خالد عبيد", "Khaled Obeid"),
    ("student10", "120230010", "دانا الخطيب", "Dana Khatib"),
    ("student11", "120230011", "إبراهيم صالح", "Ibrahim Saleh"),
    ("student12", "120230012", "هبة عمار", "Heba Ammar"),
]
COURSES = [  # code, Arabic, English, description, instructor index, enrolled students (indexes)
    ("CLD301", "الحوسبة السحابية", "Cloud Computing",
     "مفاهيم السحابة ونماذج الخدمة والحاويات ونشر التطبيقات.\nCloud concepts, service models, containers and deployment.",
     0, range(12)),
    ("DBS202", "قواعد البيانات", "Database Systems",
     "النموذج العلائقي ولغة SQL والتطبيع.\nRelational model, SQL and normalisation.", 0, range(0, 9)),
    ("WEB210", "برمجة الويب", "Web Programming",
     "بناء صفحات متجاوبة وواجهات REST.\nResponsive pages and REST interfaces.", 1, range(0, 8)),
    ("SEC320", "أمن المعلومات", "Information Security",
     "مبادئ الأمن وثغرات الويب الشائعة وطرق الوقاية منها.\nSecurity principles and common web vulnerabilities.",
     1, range(4, 12)),
    ("RES110", "مهارات البحث الأكاديمي", "Academic Research Skills",
     "صياغة سؤال البحث وتقييم المصادر وتوثيقها.\nResearch questions, sources and citation.", 2, range(0, 12, 2)),
]
LECTURES = [  # course, week, PDF, title, description
    (0, 1, "cld301-01", "مدخل إلى الحوسبة السحابية", "الخصائص الخمس، والفرق بين الاستضافة المحلية والسحابية."),
    (0, 2, "cld301-02", "نماذج الخدمة: IaaS وPaaS وSaaS", "ما يديره العميل وما يديره المزوّد في كل نموذج."),
    (0, 3, "cld301-03", "Containers and Docker", "Images, containers, volumes and a small Dockerfile."),
    (1, 1, "dbs202-01", "النموذج العلائقي والمفاتيح", "المفتاح الأساسي والأجنبي والعلاقة متعدد إلى متعدد."),
    (1, 2, "dbs202-02", "التطبيع حتى الصيغة الثالثة", "1NF و2NF و3NF مع مثال محلول."),
    (2, 1, "web210-01", "How a web request works", "DNS, TLS, HTTP methods and status codes."),
    (2, 2, "web210-02", "صفحات تتكيف مع الهاتف", "استعلامات الوسائط والخصائص المنطقية."),
    (3, 1, "sec320-01", "السرية والسلامة والتوافر", "مثلث CIA ومبدأ أقل صلاحية."),
    (3, 2, "sec320-02", "Injection, XSS and CSRF", "Three common web attacks and their defences."),
    (4, 1, "res110-01", "اختيار سؤال البحث وتوثيق المصادر", "من الموضوع الواسع إلى سؤال قابل للإجابة."),
]
ASSIGNMENTS = [  # course, days until due, max, late allowed, title, instructions
    (0, 9, 20, False, "مقارنة IaaS وPaaS",
     "اختر خدمة جامعية تعرفها، ثم وضّح في 200 كلمة أي نموذج أنسب لها: IaaS أم PaaS، مع ذكر سببين وعيب واحد."),
    (0, 16, 20, True, "Write a Dockerfile",
     "Write a Dockerfile for a small Flask application. Explain in one sentence why you ordered the lines this way."),
    (0, -4, 10, False, "خصائص الحوسبة السحابية", "اشرح ثلاثاً من خصائص NIST الخمس مع مثال من حياتك اليومية لكل منها."),
    (1, 6, 15, False, "تصميم قاعدة بيانات مكتبة",
     "صمّم جداول مكتبة جامعية (الكتب، الطلاب، الإعارات) وحدّد المفاتيح الأساسية والأجنبية، ثم تحقق من 3NF."),
    (1, -6, 10, True, "المفاتيح الأساسية والأجنبية", "ما الفرق بين المفتاح الأساسي والمفتاح الأجنبي؟ أعط مثالاً."),
    (2, 11, 20, True, "صفحة متجاوبة", "ابنِ صفحة تعريفية تعمل على الهاتف والحاسوب، وارفع شرحها ولقطاتها في ملف PDF واحد."),
    (3, 8, 10, False, "Spot the vulnerability",
     "Describe one real situation where XSS could happen in a university website and how you would prevent it."),
    (4, 13, 10, True, "سؤال بحث ومصدران", "اكتب سؤال بحث في تخصصك، واذكر مصدرين مناسبين له مع توثيقهما."),
]
SUBMISSIONS = [  # assignment, student, answer, grade, feedback, attach PDF, status
    (2, 0, "الخدمة الذاتية: أنشئ بريداً جديداً دون الاتصال بأحد. الوصول عبر الشبكة: أفتح ملفاتي من الهاتف والحاسوب. "
           "الخدمة المقاسة: يظهر لي حجم التخزين المستخدم.", 9, "إجابة واضحة وأمثلة مناسبة. اربط المثال الثالث بالتكلفة.",
     False, "graded"),
    (2, 1, "المرونة السريعة، وتجميع الموارد، والخدمة المقاسة، مع أمثلة من خدمات البث والتخزين.", 8,
     "جيد، ينقصك شرح تجميع الموارد.", False, "graded"),
    (2, 2, "الخدمة الذاتية والوصول الواسع والمرونة: أمثلتها البريد والتخزين السحابي ومنصات الاجتماعات.", None, "", False,
     "submitted"),
    (2, 3, "شرحت الخصائص في الملف المرفق.", None, "", True, "submitted"),
    (4, 0, "المفتاح الأساسي يميّز كل صف في جدوله، والمفتاح الأجنبي يشير إلى صف في جدول آخر، مثل student_id في جدول "
           "التسجيل.", 10, "ممتاز.", False, "graded"),
    (4, 4, "المفتاح الأساسي لا يتكرر، أما الأجنبي فيمكن أن يتكرر.", 7, "صحيح لكنه مختصر، أضف مثالاً.", False, "graded"),
    (0, 1, "خدمة نتائج الطلاب: أختار PaaS لأن الفريق صغير ولأن المنصة تتولى التحديثات. العيب: تحكم أقل بالنظام.",
     None, "", True, "submitted"),
    (3, 0, "الجداول المقترحة: books(id, title, isbn)، students(id, name)، loans(book_id, student_id, …)", None, "",
     False, "draft"),
    (5, 2, "أرفقت شرح الصفحة ولقطات من الهاتف والحاسوب.", None, "", True, "submitted"),
    (6, 5, "A comment box that prints text as HTML. Escape the output and use a Content-Security-Policy.", None, "",
     False, "submitted"),
]
ANNOUNCEMENTS = [  # course or None (whole university), author, title, body
    (None, "admin", "أهلاً بكم في درسك واصل",
     "يمكنكم فتح المحاضرات وحفظها على الهاتف لقراءتها دون إنترنت، وكتابة حلول الواجبات في أي وقت؛ تُحفظ المسودة تلقائياً."),
    (None, "admin", "Saving data on weak connections",
     "Open a course once while connected and press “Save offline” next to each lecture you need."),
    (0, 0, "موعد لقاء الأسئلة", "سنخصص آخر عشرين دقيقة من محاضرة الأربعاء للإجابة عن أسئلة الواجب الأول."),
    (1, 0, "تصحيح في ملف المحاضرة الثانية", "راجعوا مثال الصيغة الثالثة قبل حل واجب المكتبة."),
    (2, 1, "Project groups", "You may work alone or in pairs. Write both names on the first page."),
    (3, 1, "قراءة تحضيرية", "اقرأوا قسم XSS قبل المحاضرة القادمة."),
]


def _pdf(name, owner):
    data = (PDFS / f"{name}.pdf").read_bytes()
    f = StoredFile(name=f"{name}.pdf", size=len(data), sha256=hashlib.sha256(data).hexdigest(), data=data,
                   owner_id=owner.id)
    db.session.add(f)
    return f


def seed(admin_password, demo_password, demo=True):
    t = now()
    admin = User(email="admin@darsak.example", university_no="1001", name_ar="مدير النظام",
                 name_en="System Administrator", role="admin",
                 password_hash=hash_password(check_password_rules(admin_password)))
    db.session.add(admin)
    if not demo:
        db.session.commit()
        return 1
    check_password_rules(demo_password)

    def person(row, role):
        login, number, name_ar, name_en = row
        user = User(email=f"{login}@darsak.example", university_no=number, name_ar=name_ar, name_en=name_en,
                    role=role, password_hash=hash_password(demo_password))
        db.session.add(user)
        return user

    teachers = [person(r, "instructor") for r in INSTRUCTORS]
    students = [person(r, "student") for r in STUDENTS]
    db.session.flush()

    courses = []
    for code, ar, en, about, teacher, members in COURSES:
        course = Course(code=code, title_ar=ar, title_en=en, description=about,
                        semester=f"{t.year if t.month >= 8 else t.year - 1}/{t.year + 1 if t.month >= 8 else t.year}",
                        instructor=teachers[teacher])
        db.session.add(course)
        db.session.flush()
        db.session.add_all(Enrollment(course_id=course.id, student_id=students[i].id) for i in members)
        courses.append(course)

    for c, week, pdf, title, about in LECTURES:
        db.session.add(Lecture(course=courses[c], week=week, title=title, description=about,
                               file=_pdf(pdf, courses[c].instructor), created_at=t - timedelta(days=24 - 7 * week, hours=c)))
    assignments = []
    for c, days, top, late, title, text in ASSIGNMENTS:
        due = (t + timedelta(days=days)).replace(hour=20, minute=0, second=0, microsecond=0)
        a = Assignment(course=courses[c], title=title, instructions=text, due_at=due, max_grade=top, allow_late=late,
                       created_at=t - timedelta(days=14))
        db.session.add(a)
        assignments.append(a)
    db.session.flush()

    for a, s, answer, mark, feedback, attach, status in SUBMISSIONS:
        work, student = assignments[a], students[s]
        sent = min(work.due_at - timedelta(hours=20), t - timedelta(hours=5 + s))
        db.session.add(Submission(
            assignment=work, student=student, answer_text=answer, status=status, grade=mark, feedback=feedback,
            file=_pdf("demo-solution", student) if attach else None, saved_at=sent,
            submitted_at=None if status == "draft" else sent,
            graded_at=sent + timedelta(hours=18) if status == "graded" else None))
        if status == "graded":
            db.session.add(Notification(user_id=student.id, kind="graded", title=work.title,
                                        link=f"#/assignments/{work.id}"))
        elif status == "submitted":
            db.session.add(Notification(user_id=work.course.instructor_id, kind="new_submission", title=work.title,
                                        link=f"#/assignments/{work.id}"))
    for i, (c, author, title, text) in enumerate(ANNOUNCEMENTS):
        writer = admin if author == "admin" else teachers[author]
        db.session.add(Announcement(course=courses[c] if c is not None else None, author=writer, title=title,
                                    body=text, created_at=t - timedelta(days=i, hours=2)))
        if c is not None:
            for i_student in COURSES[c][5]:
                db.session.add(Notification(user_id=students[i_student].id, kind="announcement", title=title,
                                            link=f"#/courses/{courses[c].id}/announcements"))
    db.session.add(AuditLog(user_id=admin.id, action="demo_data_created"))
    db.session.commit()
    return sum(db.session.query(m).count() for m in (User, Course, Enrollment, Lecture, Assignment, Submission,
                                                     Announcement, Notification, StoredFile))
