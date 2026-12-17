from datetime import datetime, timedelta, timezone
from typing import Any
from sqlalchemy import func
from backend.extensions import db
from backend.models import Transaction
from backend.services.model_service import model_service

LOW_MAX = 0.30
MED_HIGH = 0.70


def classify_risk(prob: float, low_max: float = LOW_MAX, med_high: float = MED_HIGH) -> str:
    if prob < low_max:
        return "LOW"
    if prob < med_high:
        return "MEDIUM"
    return "HIGH"


def risk_or_fallback(prob: float) -> str:
    return classify_risk(prob)


def describe_prediction(prob: float, risk_level: str | None = None) -> dict[str, Any]:
    risk = risk_level or classify_risk(prob)
    confidence_pct = round(max(prob, 1.0 - prob) * 100, 2)

    if risk == "HIGH":
        return {
            "status_label": "Fraudulent",
            "headline": "Potential Fraud Detected — High Risk",
            "explanation": (
                "This transaction contains characteristics strongly associated with "
                "suspicious activity. Additional verification is recommended before approval."
            ),
            "confidence_pct": confidence_pct,
        }
    if risk == "MEDIUM":
        return {
            "status_label": "Suspicious",
            "headline": "Suspicious Transaction — Requires Verification",
            "explanation": (
                "This transaction shows unusual characteristics compared to typical "
                "activity and requires additional verification."
            ),
            "confidence_pct": confidence_pct,
        }
    return {
        "status_label": "Legitimate",
        "headline": "Legitimate Transaction — Low Risk",
        "explanation": "Transaction appears normal based on the analyzed patterns.",
        "confidence_pct": confidence_pct,
    }


def explain_prediction(feat_row: dict[str, Any], base_prob: float, top_k: int = 5) -> list[dict[str, Any]]:
    """
    Compute local feature contributions by replacing each feature with the
    fitted scaler's baseline mean and measuring the change in fraud probability.
    """
    if not model_service.loaded or not model_service.features:
        return []
    scaler = model_service.scaler
    means = getattr(scaler, "mean_", None)
    if means is None or len(means) != len(model_service.features):
        return []

    perturbed_rows: list[dict[str, Any]] = []
    for idx, fname in enumerate(model_service.features):
        clone = dict(feat_row)
        clone[fname] = float(means[idx])
        perturbed_rows.append(clone)

    try:
        perturbed_preds = model_service.predict_many(perturbed_rows)
    except Exception:
        return []

    factors: list[dict[str, Any]] = []
    for idx, (fname, res) in enumerate(zip(model_service.features, perturbed_preds)):
        delta = float(base_prob) - float(res["fraud_probability"])
        try:
            val = float(feat_row.get(fname, 0.0))
        except (TypeError, ValueError):
            val = 0.0
        factors.append({
            "feature": fname,
            "value": round(val, 4),
            "baseline_mean": round(float(means[idx]), 4),
            "impact_pct": round(delta * 100, 2),
            "abs_impact": abs(delta),
            "direction": "increases risk" if delta >= 0 else "reduces risk",
        })

    factors.sort(key=lambda item: item["abs_impact"], reverse=True)
    for f in factors:
        f.pop("abs_impact", None)
    return factors[:top_k]


def detect_anomalies(user_id: int, feat_row: dict[str, Any], amount: float) -> list[str]:
    """Identify unusual amount, frequency, or pattern signals from real inputs & DB history."""
    notes: list[str] = []

    scaler = model_service.scaler
    means = getattr(scaler, "mean_", None)
    scales = getattr(scaler, "scale_", None)
    features = model_service.features or []

    if means is not None and scales is not None and len(means) == len(features):
        extreme_pca: list[str] = []
        for idx, fname in enumerate(features):
            try:
                val = float(feat_row.get(fname, 0.0))
            except (TypeError, ValueError):
                continue
            sd = float(scales[idx]) or 1.0
            z = abs((val - float(means[idx])) / sd)
            if fname == "Amount" and z >= 2.5:
                notes.append(
                    f"Transaction amount (${amount:,.2f}) is significantly higher than typical training transactions."
                )
            elif fname.startswith("V") and z >= 3.0:
                extreme_pca.append(fname)
        if extreme_pca:
            listed = ", ".join(extreme_pca[:4])
            suffix = f" (+{len(extreme_pca) - 4} more)" if len(extreme_pca) > 4 else ""
            notes.append(f"Unusual transaction pattern detected in features: {listed}{suffix}.")

    # Check real database history using SQL aggregates (fast on large tables)
    hist_cnt, hist_avg = (
        db.session.query(
            func.count(Transaction.id),
            func.avg(Transaction.transaction_amount),
        )
        .filter(Transaction.user_id == user_id)
        .one()
    )
    if (hist_cnt or 0) >= 3 and hist_avg:
        avg_amt = float(hist_avg)
        if avg_amt > 0 and amount > avg_amt * 3.0 and amount > 100.0:
            notes.append(
                f"Amount (${amount:,.2f}) exceeds 3x your historical average (${avg_amt:,.2f})."
            )

    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=5)
    recent_count = (
        Transaction.query.filter(Transaction.user_id == user_id, Transaction.created_at >= cutoff)
        .count()
    )
    if recent_count >= 3:
        notes.append(
            f"High screening frequency: {recent_count} transactions checked within the last 5 minutes."
        )

    return notes
