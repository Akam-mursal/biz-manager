import os

from flask import Flask, send_from_directory, jsonify
from flask_cors import CORS

from config import Config
from .extensions import db, jwt
from .utils import ensure_default_settings


def create_app(config_class=Config):
    base = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    app = Flask(
        __name__,
        static_folder=os.path.join(base, "static"),
        template_folder=os.path.join(base, "templates"),
    )
    app.config.from_object(config_class)
    os.makedirs(os.path.join(base, "instance"), exist_ok=True)

    db.init_app(app)
    jwt.init_app(app)
    CORS(app)

    from .routes.auth import bp as auth_bp
    from .routes.inventory import bp as inventory_bp
    from .routes.contacts import bp as contacts_bp
    from .routes.purchases import bp as purchases_bp
    from .routes.sales import bp as sales_bp
    from .routes.finance import bp as finance_bp
    from .routes.reports import bp as reports_bp

    for bp in (auth_bp, inventory_bp, contacts_bp, purchases_bp, sales_bp,
               finance_bp, reports_bp):
        app.register_blueprint(bp)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    # ---- Frontend (HTML/CSS/JS) ----
    @app.route("/")
    def index():
        return send_from_directory(app.template_folder, "index.html")

    # Service worker must be served from root so its scope covers the whole app.
    @app.route("/sw.js")
    def service_worker():
        resp = send_from_directory(app.static_folder, "js/sw.js")
        resp.headers["Content-Type"] = "application/javascript"
        resp.headers["Service-Worker-Allowed"] = "/"
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.route("/<path:path>")
    def static_pages(path):
        full = os.path.join(app.template_folder, path)
        if os.path.isfile(full):
            return send_from_directory(app.template_folder, path)
        # SPA fallback
        return send_from_directory(app.template_folder, "index.html")

    with app.app_context():
        from . import models  # noqa: F401
        db.create_all()
        ensure_default_settings()
        _seed_admin()

    return app


def _seed_admin():
    from .models import User
    if User.query.filter_by(username="admin").first() is None:
        admin = User(name="Administrator", username="admin", role="admin")
        admin.set_password(os.environ.get("ADMIN_PASSWORD", "admin123"))
        db.session.add(admin)
        db.session.commit()
