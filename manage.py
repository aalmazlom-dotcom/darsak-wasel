"""Start-up commands.

python manage.py init    create tables and, on an empty database, the demo data
python manage.py serve   init, then start the web server (used by the Dockerfile)
"""
import os
import sys
import traceback

from sqlalchemy import text

from app import create_app
from app.models import Setting, User, db, now
from app.security import check_password_rules, hash_password


def init():
    app = create_app()
    with app.app_context():
        with db.engine.connect() as lock:
            # Two starts at the same moment (a new deploy) must not create the data twice.
            lock.execute(text("SELECT pg_advisory_lock(724001)"))
            try:
                db.create_all()
                if db.session.get(Setting, "installed_at") is None:
                    db.session.add(Setting(key="installed_at", value=now().isoformat()))
                    db.session.commit()
                if User.query.first() is None:
                    from seed.seed import seed
                    total = seed(os.getenv("ADMIN_PASSWORD", ""), os.getenv("DEMO_PASSWORD", ""),
                                 demo=os.getenv("SEED_DEMO", "true").lower() == "true")
                    print(f"[init] first start: {total} records created", flush=True)
                elif os.getenv("ADMIN_PASSWORD_RESET", "").lower() == "true":
                    admin = User.query.filter_by(role="admin").order_by(User.id).first()
                    admin.password_hash = hash_password(check_password_rules(os.getenv("ADMIN_PASSWORD", "")))
                    admin.active, admin.session_version = True, admin.session_version + 1
                    db.session.commit()
                    print(f"[init] password reset for {admin.email} - now remove ADMIN_PASSWORD_RESET", flush=True)
            finally:
                db.session.remove()
                lock.execute(text("SELECT pg_advisory_unlock(724001)"))


def serve():
    init()
    # Replace this process with gunicorn so that it receives Render's stop signal.
    os.execvp("gunicorn", ["gunicorn", "-c", "gunicorn.conf.py", "wsgi:app"])


if __name__ == "__main__":
    commands = {"init": init, "serve": serve}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    try:
        commands[sys.argv[1]]()
    except Exception as err:
        traceback.print_exc()
        code = getattr(err, "code", "")
        if code == "weak_password":
            print("\n[init] ADMIN_PASSWORD and DEMO_PASSWORD need 8+ characters with letters AND digits.\n"
                  "       Fix them in Render > Environment, then deploy again.", file=sys.stderr)
        sys.exit(1)
