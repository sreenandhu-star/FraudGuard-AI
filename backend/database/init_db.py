from backend.extensions import db
from backend.models import User
from backend.config import Config


def init_database(app):
    with app.app_context():
        db.create_all()
        admin = User.query.filter_by(role="ADMIN").first()
        if not admin:
            admin = User(
                full_name=Config.ADMIN_NAME,
                email=Config.ADMIN_EMAIL,
                role="ADMIN",
                status="active",
            )
            admin.set_password(Config.ADMIN_PASSWORD)
            db.session.add(admin)
            db.session.commit()
            print(f"Admin created: {Config.ADMIN_EMAIL}")

