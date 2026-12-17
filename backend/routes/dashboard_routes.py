from flask import Blueprint, jsonify, session
from backend.models import Transaction
from backend.utils.security import login_required

bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@bp.get("/stats")
@login_required
def stats():
    uid = session["user_id"]
    q = Transaction.query.filter_by(user_id=uid)
    total = q.count()
    fraud = q.filter_by(risk_level="HIGH").count()
    suspicious = q.filter_by(risk_level="MEDIUM").count()
    legit = total - fraud - suspicious
    rate = round((fraud / total) * 100, 2) if total else 0.0
    recent = q.order_by(Transaction.created_at.desc()).limit(6).all()
    alerts = (
        q.filter(Transaction.risk_level.in_(["HIGH", "MEDIUM"]))
        .order_by(Transaction.created_at.desc())
        .limit(6)
        .all()
    )
    return jsonify({
        "total": total,
        "fraud": fraud,
        "suspicious": suspicious,
        "legit": legit,
        "fraud_rate_pct": rate,
        "recent": [t.to_dict() for t in recent],
        "alerts": [t.to_dict() for t in alerts],
    })
