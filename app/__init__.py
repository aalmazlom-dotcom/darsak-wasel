"""Darsak Wasel - application factory."""
from flask import Flask, jsonify
from sqlalchemy import text
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import Config
from .errors import ApiError
from .models import db


def create_app(overrides=None):
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    app.config.update(overrides or {})
    Config.validate(app.config)

    # Render terminates HTTPS and forwards the original scheme/host to us.
    if app.config["PRODUCTION"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=0, x_proto=1, x_host=0)

    db.init_app(app)

    from . import security, web
    security.init_app(app)
    web.init_app(app)

    from .api import register_api
    register_api(app)

    @app.get("/healthz")
    def healthz():
        """Used by Render: only 200 when the database answers too."""
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify(status="ok", database="ok")
        except Exception:
            app.logger.exception("health check failed")
            return jsonify(status="error", database="unavailable"), 503

    @app.errorhandler(ApiError)
    def api_error(err):
        db.session.rollback()
        return jsonify(error=err.code, field=err.field), err.status

    @app.errorhandler(HTTPException)
    def http_error(err):
        codes = {404: "not_found", 405: "method_not_allowed", 413: "file_too_large", 400: "bad_request"}
        return jsonify(error=codes.get(err.code, "http_error")), err.code

    @app.errorhandler(Exception)
    def unexpected(err):
        db.session.rollback()
        app.logger.exception("unhandled error")  # details go to the log, never to the user
        return jsonify(error="server_error"), 500

    return app
