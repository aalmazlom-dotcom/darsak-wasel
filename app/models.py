"""Database tables (PostgreSQL)."""
import uuid
from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

ADMIN, INSTRUCTOR, STUDENT = "admin", "instructor", "student"
ROLES = (ADMIN, INSTRUCTOR, STUDENT)


def now():
    return datetime.now(timezone.utc)


def pk():
    return db.Column(db.Integer, primary_key=True)


def fk(target, ondelete="CASCADE", nullable=False):
    return db.Column(db.ForeignKey(target, ondelete=ondelete), nullable=nullable, index=True)


def timestamp(**kw):
    return db.Column(db.DateTime(timezone=True), **kw)


class User(db.Model):
    __tablename__ = "users"
    id = pk()
    email = db.Column(db.String(160), unique=True, nullable=False)
    university_no = db.Column(db.String(20), unique=True, nullable=False)
    name_ar = db.Column(db.String(120), nullable=False)
    name_en = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(12), nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    active = db.Column(db.Boolean, nullable=False, default=True)
    # Raised on password change / deactivation: every older session stops working.
    session_version = db.Column(db.Integer, nullable=False, default=1)
    created_at = timestamp(nullable=False, default=now)
    last_login_at = timestamp()
    __table_args__ = (db.CheckConstraint("role IN ('admin','instructor','student')", name="ck_user_role"),)


class Course(db.Model):
    __tablename__ = "courses"
    id = pk()
    code = db.Column(db.String(20), unique=True, nullable=False)
    title_ar = db.Column(db.String(160), nullable=False)
    title_en = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    semester = db.Column(db.String(40), nullable=False, default="")
    active = db.Column(db.Boolean, nullable=False, default=True)
    instructor_id = fk("users.id", ondelete="RESTRICT")
    created_at = timestamp(nullable=False, default=now)
    instructor = db.relationship("User", lazy="joined")


class Enrollment(db.Model):
    __tablename__ = "enrollments"
    id = pk()
    course_id = fk("courses.id")
    student_id = fk("users.id")
    created_at = timestamp(nullable=False, default=now)
    __table_args__ = (db.UniqueConstraint("course_id", "student_id"),)


class StoredFile(db.Model):
    """PDF bytes live in PostgreSQL because Render's free disk is wiped on restart."""
    __tablename__ = "files"
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(200), nullable=False)
    size = db.Column(db.Integer, nullable=False)
    sha256 = db.Column(db.String(64), nullable=False)
    owner_id = fk("users.id", ondelete="SET NULL", nullable=True)
    created_at = timestamp(nullable=False, default=now)
    data = db.deferred(db.Column(db.LargeBinary, nullable=False))  # loaded only on download


class Lecture(db.Model):
    __tablename__ = "lectures"
    id = pk()
    course_id = fk("courses.id")
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    week = db.Column(db.Integer, nullable=False, default=1)
    file_id = fk("files.id", ondelete="RESTRICT")
    created_at = timestamp(nullable=False, default=now)
    course = db.relationship("Course")
    file = db.relationship("StoredFile", lazy="joined")


class Assignment(db.Model):
    __tablename__ = "assignments"
    id = pk()
    course_id = fk("courses.id")
    title = db.Column(db.String(200), nullable=False)
    instructions = db.Column(db.Text, nullable=False, default="")
    due_at = timestamp(nullable=False, index=True)
    max_grade = db.Column(db.Integer, nullable=False, default=10)
    allow_late = db.Column(db.Boolean, nullable=False, default=False)
    file_id = fk("files.id", ondelete="RESTRICT", nullable=True)
    created_at = timestamp(nullable=False, default=now)
    course = db.relationship("Course", lazy="joined")
    file = db.relationship("StoredFile", lazy="joined")


class Submission(db.Model):
    __tablename__ = "submissions"
    id = pk()
    assignment_id = fk("assignments.id")
    student_id = fk("users.id")
    status = db.Column(db.String(10), nullable=False, default="draft")  # draft | submitted | graded
    answer_text = db.Column(db.Text, nullable=False, default="")
    file_id = fk("files.id", ondelete="RESTRICT", nullable=True)
    saved_at = timestamp(nullable=False, default=now)
    submitted_at = timestamp()
    late = db.Column(db.Boolean, nullable=False, default=False)
    grade = db.Column(db.Numeric(6, 2))
    feedback = db.Column(db.Text, nullable=False, default="")
    graded_at = timestamp()
    assignment = db.relationship("Assignment")
    student = db.relationship("User", lazy="joined")
    file = db.relationship("StoredFile", lazy="joined")
    __table_args__ = (db.UniqueConstraint("assignment_id", "student_id"),)


class Announcement(db.Model):
    __tablename__ = "announcements"
    id = pk()
    course_id = fk("courses.id", nullable=True)  # NULL = the whole university
    author_id = fk("users.id", ondelete="SET NULL", nullable=True)
    title = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = timestamp(nullable=False, default=now, index=True)
    course = db.relationship("Course", lazy="joined")
    author = db.relationship("User", lazy="joined")


class Notification(db.Model):
    __tablename__ = "notifications"
    id = pk()
    user_id = fk("users.id")
    kind = db.Column(db.String(30), nullable=False)  # the browser translates it
    title = db.Column(db.String(200), nullable=False, default="")
    link = db.Column(db.String(120), nullable=False, default="")
    read = db.Column(db.Boolean, nullable=False, default=False)
    created_at = timestamp(nullable=False, default=now)


class AuditLog(db.Model):
    __tablename__ = "audit_log"
    id = pk()
    user_id = fk("users.id", ondelete="SET NULL", nullable=True)
    action = db.Column(db.String(40), nullable=False)
    detail = db.Column(db.String(200), nullable=False, default="")
    ip = db.Column(db.String(45), nullable=False, default="")
    created_at = timestamp(nullable=False, default=now, index=True)
    user = db.relationship("User", lazy="joined")


class LoginAttempt(db.Model):
    """Failed logins; used to slow down password guessing."""
    __tablename__ = "login_attempts"
    id = pk()
    email = db.Column(db.String(160), nullable=False, index=True)
    ip = db.Column(db.String(45), nullable=False, index=True)
    created_at = timestamp(nullable=False, default=now, index=True)


class Setting(db.Model):
    __tablename__ = "settings"
    key = db.Column(db.String(40), primary_key=True)
    value = db.Column(db.String(200), nullable=False)
