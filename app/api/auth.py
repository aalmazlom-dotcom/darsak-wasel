from flask import current_app, g, jsonify, session

from werkzeug.security import check_password_hash

from ..errors import ApiError
from ..models import db
from ..security import audit, authenticate, check_password_rules, csrf_token, hash_password, require, start_session
from ..services import body, text_field, user_json
from . import api


@api.get("/session")
def get_session():
    """Who am I + the CSRF token every POST/PUT/DELETE must send back."""
    return jsonify(user=user_json(g.user, private=True) if g.user else None, csrf=csrf_token(),
                   max_pdf_bytes=current_app.config["MAX_PDF_BYTES"])


@api.post("/session")
def login():
    data = body()
    email = text_field(data, "email", 160).lower()
    password = data.get("password")
    if not isinstance(password, str) or not 0 < len(password) <= 128:
        raise ApiError("invalid_credentials", 401)
    user = authenticate(email, password)
    return jsonify(user=user_json(user, private=True), csrf=csrf_token(),
                   max_pdf_bytes=current_app.config["MAX_PDF_BYTES"])


@api.delete("/session")
def logout():
    if g.user:
        audit("logout")
        db.session.commit()
    session.clear()
    response = jsonify(ok=True, csrf=csrf_token())
    response.headers["Clear-Site-Data"] = '"cache"'  # shared phones: leave nothing behind
    return response


@api.put("/me/password")
@require()
def change_password():
    data = body()
    if not check_password_hash(g.user.password_hash, str(data.get("current_password", ""))[:128]):
        raise ApiError("wrong_password", 400, "current_password")
    g.user.password_hash = hash_password(check_password_rules(data.get("password")))
    g.user.session_version += 1  # sign out every other device
    audit("password_changed")
    db.session.commit()
    start_session(g.user)
    return jsonify(ok=True, csrf=csrf_token())
