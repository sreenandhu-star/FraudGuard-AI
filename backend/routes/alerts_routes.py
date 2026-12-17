from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, session
from sqlalchemy import case, func
from backend.extensions import db
from backend.models import Transaction, AlertReview
from backend.utils.security import login_required

bp = Blueprint("alerts", __name__, url_prefix="/api/alerts")

VALID_STATUSES = ("pending", "confirmed_fraud", "false_positive")


@bp.get("")
@login_required
def list_alerts():
    uid = int(session["user_id"])
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 20, type=int), 1), 100)
    risk = (request.args.get("risk") or "").strip().upper()
    review_filter = (request.args.get("review_status") or "").strip().lower()

    # Fast SQL summary counts
    high_cnt, med_cnt = (
        db.session.query(
            func.coalesce(func.sum(case((Transaction.risk_level == "HIGH", 1), else_=0)), 0),
            func.coalesce(func.sum(case((Transaction.risk_level == "MEDIUM", 1), else_=0)), 0),
        )
        .filter(Transaction.user_id == uid, Transaction.risk_level.in_(["HIGH", "MEDIUM"]))
        .one()
    )
    confirmed_cnt, cleared_cnt = (
        db.session.query(
            func.coalesce(func.sum(case((AlertReview.review_status == "confirmed_fraud", 1), else_=0)), 0),
            func.coalesce(func.sum(case((AlertReview.review_status == "false_positive", 1), else_=0)), 0),
        )
        .filter(AlertReview.user_id == uid)
        .one()
    )
    total_alerts = int(high_cnt or 0) + int(med_cnt or 0)
    pending_cnt = max(total_alerts - int(confirmed_cnt or 0) - int(cleared_cnt or 0), 0)

    q = (
        db.session.query(Transaction, AlertReview)
        .outerjoin(AlertReview, Transaction.transaction_id == AlertReview.transaction_id)
        .filter(Transaction.user_id == uid)
    )

    if risk in ("HIGH", "MEDIUM"):
        q = q.filter(Transaction.risk_level == risk)
    else:
        q = q.filter(Transaction.risk_level.in_(["HIGH", "MEDIUM"]))

    if review_filter == "pending":
        q = q.filter((AlertReview.id.is_(None)) | (AlertReview.review_status == "pending"))
    elif review_filter in ("confirmed_fraud", "false_positive"):
        q = q.filter(AlertReview.review_status == review_filter)

    q = q.order_by(Transaction.created_at.desc())
    total = q.count()
    pages = max((total + per_page - 1) // per_page, 1)
    rows = q.offset((page - 1) * per_page).limit(per_page).all()

    items = []
    for t, rev in rows:
        d = t.to_dict()
        d["review_status"] = rev.review_status if rev else "pending"
        d["review_notes"] = (rev.notes or "") if rev else ""
        items.append(d)

    return jsonify({
        "summary": {
            "total": total_alerts,
            "high": int(high_cnt or 0),
            "medium": int(med_cnt or 0),
            "pending": pending_cnt,
            "confirmed_fraud": int(confirmed_cnt or 0),
            "false_positive": int(cleared_cnt or 0),
        },
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": pages,
    })


@bp.put("/<transaction_id>/review")
@login_required
def update_review(transaction_id):
    uid = int(session["user_id"])
    t = Transaction.query.filter_by(transaction_id=transaction_id).first()
    if not t:
        return jsonify({"error": "Transaction not found"}), 404
    if t.user_id != uid and session.get("role") != "ADMIN":
        return jsonify({"error": "Forbidden"}), 403

    data = request.get_json(silent=True) or {}
    status = (data.get("review_status") or "pending").strip().lower()
    if status not in VALID_STATUSES:
        return jsonify({"error": f"Invalid review_status. Use one of: {VALID_STATUSES}"}), 400
    notes = (data.get("notes") or "").strip()[:1000]

    rev = AlertReview.query.filter_by(transaction_id=transaction_id).first()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if not rev:
        rev = AlertReview(
            transaction_id=transaction_id,
            user_id=t.user_id,
            review_status=status,
            notes=notes,
            updated_at=now,
        )
        db.session.add(rev)
    else:
        rev.review_status = status
        rev.notes = notes
        rev.updated_at = now

    db.session.commit()
    return jsonify({"message": "Alert review saved", "review": rev.to_dict()})
