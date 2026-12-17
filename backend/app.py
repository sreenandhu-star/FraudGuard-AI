from pathlib import Path
from flask import Flask, render_template, session, redirect, abort

from backend.config import Config
from backend.extensions import db, cors, csrf
from backend.database.init_db import init_database
from backend.services.model_service import model_service


def create_app():
    base = Path(__file__).resolve().parent.parent
    app = Flask(
        __name__,
        template_folder=str(base / "frontend" / "templates"),
        static_folder=str(base / "frontend" / "static"),
        static_url_path="/static",
    )
    app.config.from_object(Config)
    Path(app.config["INSTANCE_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["REPORT_DIR"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    cors.init_app(app, supports_credentials=True)
    csrf.init_app(app)

    # Try loading model early (non-fatal; prediction routes will surface clear errors if missing)
    try:
        model_service.load()
        print("Model loaded successfully")
    except Exception as e:
        print(f"Model not loaded yet: {e}")

    # Register API blueprints
    from backend.routes.auth_routes import bp as auth_bp
    from backend.routes.dashboard_routes import bp as dash_bp
    from backend.routes.prediction_routes import bp as pred_bp
    from backend.routes.analytics_routes import bp as ana_bp
    from backend.routes.history_routes import bp as hist_bp
    from backend.routes.alerts_routes import bp as alerts_bp
    from backend.routes.report_routes import bp as rep_bp
    from backend.routes.profile_routes import bp as prof_bp
    from backend.routes.admin_routes import bp as admin_bp

    for b in (auth_bp, dash_bp, pred_bp, ana_bp, hist_bp, alerts_bp, rep_bp, prof_bp, admin_bp):
        app.register_blueprint(b)
        csrf.exempt(b)

    init_database(app)

    # --- Page routes -----------------------------------------------------
    @app.route("/")
    def home():
        return render_template("index.html")

    @app.route("/about")
    def about_page():
        return render_template("about.html")

    @app.route("/risk-rules")
    def risk_rules_page():
        if "user_id" not in session:
            return redirect("/login")
        return render_template("risk_rules.html")

    @app.route("/guide")
    def guide_page():
        return render_template("guide.html")

    @app.route("/login")
    def login_page():
        return render_template("login.html")

    @app.route("/register")
    def register_page():
        return render_template("register.html")

    @app.route("/dashboard")
    def dashboard_page():
        if "user_id" not in session:
            return redirect("/login")
        return render_template("dashboard.html")

    @app.route("/prediction")
    def prediction_page():
        if "user_id" not in session:
            return redirect("/login")
        return render_template("prediction.html")

    @app.route("/batch")
    def batch_page():
        if "user_id" not in session:
            return redirect("/login")
        return render_template("batch.html")

    @app.route("/alerts")
    def alerts_page():
        if "user_id" not in session:
            return redirect("/login")
        return render_template("alerts.html")

    @app.route("/analytics")
    def analytics_page():
        if "user_id" not in session:
            return redirect("/login")
        return render_template("analytics.html")

    @app.route("/history")
    def history_page():
        if "user_id" not in session:
            return redirect("/login")
        return render_template("history.html")

    @app.route("/transaction/<transaction_id>")
    def transaction_detail_page(transaction_id):
        if "user_id" not in session:
            return redirect("/login")
        return render_template("transaction_detail.html", transaction_id=transaction_id)

    @app.route("/reports")
    def reports_page():
        if "user_id" not in session:
            return redirect("/login")
        return render_template("reports.html")

    @app.route("/profile")
    def profile_page():
        if "user_id" not in session:
            return redirect("/login")
        return render_template("profile.html")

    @app.route("/admin")
    def admin_page():
        if "user_id" not in session:
            return redirect("/login")
        if session.get("role") != "ADMIN":
            abort(403)
        return render_template("admin.html")

    # --- Error handlers --------------------------------------------------
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("403.html"), 403

    @app.errorhandler(404)
    def notfound(e):
        return render_template("404.html"), 404

    return app
