from flask import Blueprint, request, jsonify, session
from sqlalchemy import func
from backend.extensions import db
from backend.models import User, Transaction
from backend.services.model_service import model_service
from backend.utils.security import admin_required

bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@bp.get("/overview")
@admin_required
def overview():
    total_users = User.query.count()
    active_users = User.query.filter_by(status="active").count()
    total_tx = Transaction.query.count()
    fraud_tx = Transaction.query.filter_by(prediction=1).count()
    rate = round((fraud_tx / total_tx) * 100, 2) if total_tx else 0.0
    return jsonify({
        "total_users": total_users,
        "active_users": active_users,
        "total_transactions": total_tx,
        "fraud_transactions": fraud_tx,
        "fraud_rate_pct": rate,
        "model_loaded": model_service.loaded,
        "model_meta": model_service.meta if model_service.loaded else None,
    })


@bp.get("/users")
@admin_required
def list_users():
    counts = {
        uid: cnt
        for uid, cnt in (
            db.session.query(Transaction.user_id, func.count(Transaction.id))
            .group_by(Transaction.user_id)
            .all()
        )
    }
    users = User.query.order_by(User.created_at.desc()).all()
    out = []
    for u in users:
        d = u.to_dict()
        d["transaction_count"] = counts.get(u.id, 0)
        out.append(d)
    return jsonify({"users": out})


@bp.patch("/users/<int:user_id>/status")
@admin_required
def update_status(user_id):
    if user_id == session["user_id"]:
        return jsonify({"error": "Cannot disable your own admin account"}), 400
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    data = request.get_json(silent=True) or {}
    new_status = data.get("status")
    if new_status not in ("active", "disabled"):
        return jsonify({"error": "Status must be 'active' or 'disabled'"}), 400
    user.status = new_status
    db.session.commit()
    return jsonify({"message": "User status updated", "user": user.to_dict()})


@bp.patch("/users/<int:user_id>/role")
@admin_required
def update_role(user_id):
    if user_id == session["user_id"]:
        return jsonify({"error": "Cannot change your own role"}), 400
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    data = request.get_json(silent=True) or {}
    new_role = data.get("role")
    if new_role not in ("USER", "ADMIN"):
        return jsonify({"error": "Role must be 'USER' or 'ADMIN'"}), 400
    user.role = new_role
    db.session.commit()
    return jsonify({"message": "User role updated", "user": user.to_dict()})


@bp.get("/transactions")
@admin_required
def recent_transactions():
    rows = (
        db.session.query(Transaction, User.email)
        .outerjoin(User, Transaction.user_id == User.id)
        .order_by(Transaction.created_at.desc())
        .limit(50)
        .all()
    )
    out = []
    for t, user_email in rows:
        d = t.to_dict()
        d["user_email"] = user_email or ""
        out.append(d)
    return jsonify({"transactions": out})
