"""Login sessions, RBAC, CSRF, rate limiting and HTTP security headers."""
import gzip
import hmac
import secrets
from datetime import timedelta
from functools import wraps

from flask import current_app, g, redirect, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from .errors import ApiError
from .models import AuditLog, LoginAttempt, User, db, now

WINDOW = timedelta(minutes=15)
MAX_PER_EMAIL_AND_IP = 5
MAX_PER_EMAIL = 20
MAX_PER_IP = 50
# Checked when the e-mail is unknown, so response time does not reveal which e-mails exist.
_DUMMY_HASH = generate_password_hash(secrets.token_hex(16))


# ---------- passwords ----------
def hash_password(password):
    return generate_password_hash(password)  # salted scrypt


def check_password_rules(password):
    ok = isinstance(password, str) and 8 <= len(password) <= 128
    if not ok or password.isalpha() or password.isdigit():
        raise ApiError("weak_password", 400, "password")
    return password


# ---------- client address ----------
def client_ip():
    if current_app.config["PRODUCTION"]:
        # Set by Cloudflare in front of Render; a visitor cannot override it.
        ip = request.headers.get("CF-Connecting-IP") or request.headers.get("True-Client-IP")
        if ip:
            return ip.strip()[:45]
    return (request.remote_addr or "")[:45]


# ---------- login ----------
def authenticate(email, password):
    ip, since = client_ip(), now() - WINDOW
    recent = LoginAttempt.query.filter(LoginAttempt.created_at > since)
    if (
        recent.filter_by(email=email, ip=ip).count() >= MAX_PER_EMAIL_AND_IP
        or recent.filter_by(email=email).count() >= MAX_PER_EMAIL
        or recent.filter_by(ip=ip).count() >= MAX_PER_IP
    ):
        raise ApiError("too_many_attempts", 429)

    user = User.query.filter_by(email=email).first()
    valid = check_password_hash(user.password_hash if user else _DUMMY_HASH, password)
    if not (user and valid and user.active):
        db.session.add(LoginAttempt(email=email, ip=ip))
        audit("login_failed", email, user=user)
        db.session.commit()
        raise ApiError("invalid_credentials", 401)

    LoginAttempt.query.filter_by(email=email, ip=ip).delete()
    LoginAttempt.query.filter(LoginAttempt.created_at < now() - timedelta(days=1)).delete()
    user.last_login_at = now()
    audit("login", user=user)
    db.session.commit()
    start_session(user)
    return user


def start_session(user):
    session.clear()  # new session id + new CSRF token (prevents session fixation)
    session.permanent = True
    session["uid"], session["ver"] = user.id, user.session_version
    csrf_token()


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


# ---------- RBAC ----------
def require(*roles):
    """Allow only signed-in users, optionally limited to the given roles."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if g.user is None:
                raise ApiError("login_required", 401)
            if roles and g.user.role not in roles:
                raise ApiError("forbidden", 403)
            return view(*args, **kwargs)
        return wrapper
    return decorator


def audit(action, detail="", user=None):
    user = user or g.get("user")
    db.session.add(AuditLog(user_id=user.id if user else None, action=action,
                            detail=str(detail)[:200], ip=client_ip()))


# ---------- request hooks ----------
def init_app(app):
    @app.before_request
    def force_https():
        if app.config["PRODUCTION"] and request.headers.get("X-Forwarded-Proto") == "http":
            return redirect(request.url.replace("http://", "https://", 1), 308)

    @app.before_request
    def load_user():
        g.user = None
        if not request.path.startswith("/api/") or "uid" not in session:
            return
        user = db.session.get(User, session["uid"])
        if user and user.active and user.session_version == session.get("ver"):
            g.user = user
        else:
            session.clear()

    @app.before_request
    def check_csrf():
        if request.path.startswith("/api/") and request.method in ("POST", "PUT", "DELETE", "PATCH"):
            sent = request.headers.get("X-CSRF-Token", "")
            if not hmac.compare_digest(sent.encode(), session.get("csrf", "").encode()) or not sent:
                raise ApiError("csrf_failed", 403)

    @app.after_request
    def finish(response):
        h = response.headers
        h["X-Content-Type-Options"] = "nosniff"
        h["X-Frame-Options"] = "DENY"
        h["Referrer-Policy"] = "same-origin"
        h["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"
        h["Cross-Origin-Opener-Policy"] = "same-origin"
        h["Cross-Origin-Resource-Policy"] = "same-origin"
        h.setdefault("Content-Security-Policy",
                     "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; "
                     "font-src 'self'; connect-src 'self'; manifest-src 'self'; worker-src 'self'; "
                     "form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        if app.config["PRODUCTION"]:
            h["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        if request.path.startswith("/api/") and response.mimetype == "application/json":
            h["Cache-Control"] = "private, no-cache"
            _shrink_json(response)
        return response


def _shrink_json(response):
    """Unchanged answers cost almost nothing (304) and the rest is gzipped."""
    if request.method != "GET" or response.status_code != 200 or request.path.endswith("/session"):
        return
    body = response.get_data()
    response.add_etag(weak=True)
    response.make_conditional(request)
    if response.status_code == 200 and len(body) > 800 and "gzip" in request.headers.get("Accept-Encoding", ""):
        response.set_data(gzip.compress(body, 6))
        response.headers["Content-Encoding"] = "gzip"
    response.vary.add("Accept-Encoding")
