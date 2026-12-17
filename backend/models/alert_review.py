from datetime import datetime, timezone
from backend.extensions import db


def _utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AlertReview(db.Model):
    __tablename__ = "alert_reviews"

    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    review_status = db.Column(db.String(32), nullable=False, default="pending")  # pending / confirmed_fraud / false_positive
    notes = db.Column(db.Text, nullable=True)
    updated_at = db.Column(db.DateTime, default=_utc_now, onupdate=_utc_now, nullable=False)

    def to_dict(self):
        return {
            "transaction_id": self.transaction_id,
            "user_id": self.user_id,
            "review_status": self.review_status,
            "notes": self.notes or "",
            "updated_at": self.updated_at.isoformat(),
        }
