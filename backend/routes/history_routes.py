import io
import json
import pandas as pd
from flask import Blueprint, request, jsonify, session, send_file
from backend.extensions import db
from backend.models import Transaction, AlertReview
from backend.services.fraud_service import describe_prediction, explain_prediction
from backend.utils.security import login_required

bp = Blueprint("history", __name__, url_prefix="/api/history")


def _filtered_query():
    uid = session["user_id"]
    q = Transaction.query.filter_by(user_id=uid)

    search = (request.args.get("search") or "").strip()
    if search:
        q = q.filter(Transaction.transaction_id.ilike(f"%{search}%"))

    rl = (request.args.get("risk") or "").strip().upper()
    if rl in ("LOW", "MEDIUM", "HIGH"):
        q = q.filter_by(risk_level=rl)

    pred = request.args.get("prediction")
    if pred in ("0", "1"):
        q = q.filter_by(prediction=int(pred))

    return q.order_by(Transaction.created_at.desc())


@bp.get("")
@login_required
def list_history():
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 20, type=int), 1), 100)

    q = _filtered_query()
    pagination = q.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "items": [t.to_dict() for t in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "pages": pagination.pages,
    })


@bp.get("/export")
@login_required
def export_history():
    rows = [t.to_dict() for t in _filtered_query().limit(25000).all()]
    cols = pd.Index([
        "transaction_id", "transaction_amount", "prediction",
        "prediction_label", "status_label", "fraud_probability",
        "confidence_pct", "risk_level", "created_at",
    ])
    df = pd.DataFrame(rows) if rows else pd.DataFrame(columns=cols)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return send_file(
        io.BytesIO(buf.getvalue().encode("utf-8")),
        mimetype="text/csv",
        as_attachment=True,
        download_name="transaction_history.csv",
    )


@bp.get("/<transaction_id>")
@login_required
def detail(transaction_id):
    t = Transaction.query.filter_by(transaction_id=transaction_id).first()
    if not t:
        return jsonify({"error": "Transaction not found"}), 404
    if t.user_id != session["user_id"] and session.get("role") != "ADMIN":
        return jsonify({"error": "Forbidden"}), 403

    data = t.to_dict()
    try:
        features = json.loads(t.features_json) if t.features_json else {}
    except Exception:
        features = {}
    data["features"] = features
    data["summary"] = describe_prediction(t.fraud_probability, t.risk_level)
    data["factors"] = explain_prediction(features, t.fraud_probability, top_k=5) if features else []

    rev = AlertReview.query.filter_by(transaction_id=transaction_id).first()
    data["review"] = rev.to_dict() if rev else {
        "transaction_id": transaction_id,
        "review_status": "pending",
        "notes": "",
    }
    return jsonify({"transaction": data})


@bp.delete("/<transaction_id>")
@login_required
def delete_item(transaction_id):
    t = Transaction.query.filter_by(transaction_id=transaction_id).first()
    if not t:
        return jsonify({"error": "Transaction not found"}), 404
    if t.user_id != session["user_id"] and session.get("role") != "ADMIN":
        return jsonify({"error": "Forbidden"}), 403
    AlertReview.query.filter_by(transaction_id=transaction_id).delete()
    db.session.delete(t)
    db.session.commit()
    return jsonify({"message": "Transaction deleted"})
