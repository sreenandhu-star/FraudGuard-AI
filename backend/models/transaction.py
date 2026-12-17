from datetime import datetime, timezone
from backend.extensions import db


def _utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Transaction(db.Model):
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    transaction_amount = db.Column(db.Float, nullable=False)
    prediction = db.Column(db.Integer, nullable=False)          # 0 or 1
    fraud_probability = db.Column(db.Float, nullable=False)     # 0..1
    risk_level = db.Column(db.String(10), nullable=False)       # LOW/MEDIUM/HIGH
    features_json = db.Column(db.Text, nullable=True)           # raw 30 features
    created_at = db.Column(db.DateTime, default=_utc_now, nullable=False, index=True)

    def to_dict(self):
        prob = float(self.fraud_probability or 0.0)
        if self.risk_level == "HIGH":
            status_label = "Fraudulent"
        elif self.risk_level == "MEDIUM":
            status_label = "Suspicious"
        else:
            status_label = "Legitimate"

        return {
            "id": self.id,
            "transaction_id": self.transaction_id,
            "user_id": self.user_id,
            "transaction_amount": self.transaction_amount,
            "prediction": self.prediction,
            "prediction_label": "Fraudulent" if self.prediction == 1 else "Legitimate",
            "status_label": status_label,
            "fraud_probability": prob,
            "fraud_probability_pct": round(prob * 100, 2),
            "confidence_pct": round(max(prob, 1.0 - prob) * 100, 2),
            "risk_level": self.risk_level,
            "created_at": self.created_at.isoformat(),
        }
