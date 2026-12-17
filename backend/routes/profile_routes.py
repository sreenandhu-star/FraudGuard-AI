from flask import Blueprint, request, jsonify, session
from backend.extensions import db
from backend.models import User, Transaction
from backend.utils.security import login_required
from backend.utils.validators import password_strength

bp = Blueprint("profile", __name__, url_prefix="/api/profile")


@bp.get("")
@login_required
def get_profile():
    user = db.session.get(User, session["user_id"])
    if not user:
        return jsonify({"error": "User not found"}), 404
    tx_count = Transaction.query.filter_by(user_id=user.id).count()
    fraud_count = Transaction.query.filter_by(user_id=user.id, prediction=1).count()
    return jsonify({
        "user": user.to_dict(),
        "stats": {"total_predictions": tx_count, "fraud_flagged": fraud_count},
    })


@bp.put("")
@login_required
def update_profile():
    user = db.session.get(User, session["user_id"])
    if not user:
        return jsonify({"error": "User not found"}), 404
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    if len(full_name) < 2:
        return jsonify({"error": "Full name must be at least 2 characters"}), 400
    user.full_name = full_name
    db.session.commit()
    session["name"] = user.full_name
    return jsonify({"message": "Profile updated", "user": user.to_dict()})


@bp.put("/password")
@login_required
def change_password():
    user = db.session.get(User, session["user_id"])
    if not user:
        return jsonify({"error": "User not found"}), 404
    data = request.get_json(silent=True) or {}
    current_pw = data.get("current_password") or ""
    new_pw = data.get("new_password") or ""
    confirm_pw = data.get("confirm_password") or ""

    if not user.check_password(current_pw):
        return jsonify({"error": "Current password is incorrect"}), 400
    if new_pw != confirm_pw:
        return jsonify({"error": "New passwords do not match"}), 400
    if password_strength(new_pw) == "weak":
        return jsonify({"error": "Password too weak (min 8 chars, mix cases/numbers)"}), 400

    user.set_password(new_pw)
    db.session.commit()
    return jsonify({"message": "Password changed successfully"})

