"""REST API, version 1. Each module groups the endpoints of one resource."""
from flask import Blueprint

api = Blueprint("api", __name__, url_prefix="/api/v1")


def register_api(app):
    from . import admin, announcements, assignments, auth, courses, files, notifications, users  # noqa: F401
    app.register_blueprint(api)
