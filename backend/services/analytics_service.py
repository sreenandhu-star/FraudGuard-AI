import json
from pathlib import Path
import pandas as pd
from sqlalchemy import case, func
from backend.extensions import db
from backend.models import Transaction
from backend.config import Config


def get_analytics_summary(user_id: int | None = None) -> dict:
    """Compute live transaction analytics using fast SQL aggregations."""
    filters = []
    if user_id is not None:
        filters.append(Transaction.user_id == user_id)

    agg = (
        db.session.query(
            func.count(Transaction.id),
            func.coalesce(func.sum(case((Transaction.risk_level == "HIGH", 1), else_=0)), 0),
            func.coalesce(func.sum(case((Transaction.risk_level == "MEDIUM", 1), else_=0)), 0),
            func.coalesce(func.sum(Transaction.transaction_amount), 0.0),
            func.coalesce(
                func.sum(
                    case(
                        (Transaction.risk_level == "HIGH", Transaction.transaction_amount),
                        else_=0.0,
                    )
                ),
                0.0,
            ),
            # Amount buckets
            func.coalesce(func.sum(case((Transaction.transaction_amount < 10, 1), else_=0)), 0),
            func.coalesce(func.sum(case(((Transaction.transaction_amount >= 10) & (Transaction.transaction_amount < 100), 1), else_=0)), 0),
            func.coalesce(func.sum(case(((Transaction.transaction_amount >= 100) & (Transaction.transaction_amount < 1000), 1), else_=0)), 0),
            func.coalesce(func.sum(case(((Transaction.transaction_amount >= 1000) & (Transaction.transaction_amount < 10000), 1), else_=0)), 0),
            func.coalesce(func.sum(case((Transaction.transaction_amount >= 10000, 1), else_=0)), 0),
            # Probability buckets
            func.coalesce(func.sum(case((Transaction.fraud_probability < 0.1, 1), else_=0)), 0),
            func.coalesce(func.sum(case(((Transaction.fraud_probability >= 0.1) & (Transaction.fraud_probability < 0.3), 1), else_=0)), 0),
            func.coalesce(func.sum(case(((Transaction.fraud_probability >= 0.3) & (Transaction.fraud_probability < 0.7), 1), else_=0)), 0),
            func.coalesce(func.sum(case(((Transaction.fraud_probability >= 0.7) & (Transaction.fraud_probability < 0.9), 1), else_=0)), 0),
            func.coalesce(func.sum(case((Transaction.fraud_probability >= 0.9, 1), else_=0)), 0),
        )
        .filter(*filters)
        .one()
    )

    total = int(agg[0] or 0)
    fraud = int(agg[1] or 0)
    suspicious = int(agg[2] or 0)
    legit = total - fraud - suspicious
    fraud_rate = round((fraud / total) * 100, 2) if total else 0.0
    total_amount = round(float(agg[3] or 0.0), 2)
    fraud_amount = round(float(agg[4] or 0.0), 2)

    daily_rows = (
        db.session.query(
            func.date(Transaction.created_at).label("d"),
            func.count(Transaction.id),
            func.coalesce(func.sum(case((Transaction.risk_level == "HIGH", 1), else_=0)), 0),
        )
        .filter(*filters)
        .group_by("d")
        .order_by("d")
        .limit(60)
        .all()
    )
    daily = [{"date": str(r[0]), "count": int(r[1]), "fraud": int(r[2] or 0)} for r in daily_rows]

    risk_counts = {"LOW": legit, "MEDIUM": suspicious, "HIGH": fraud}
    labels = ["0-10", "10-100", "100-1K", "1K-10K", "10K+"]
    dist = [int(agg[5] or 0), int(agg[6] or 0), int(agg[7] or 0), int(agg[8] or 0), int(agg[9] or 0)]

    p_labels = ["0-10%", "10-30%", "30-70%", "70-90%", "90-100%"]
    p_dist = [int(agg[10] or 0), int(agg[11] or 0), int(agg[12] or 0), int(agg[13] or 0), int(agg[14] or 0)]

    return {
        "live": {
            "total": total,
            "fraud": fraud,
            "suspicious": suspicious,
            "legit": legit,
            "fraud_rate_pct": fraud_rate,
            "total_amount": total_amount,
            "fraud_amount": fraud_amount,
        },
        "daily": daily,
        "risk_breakdown": risk_counts,
        "amount_dist": {"labels": labels, "values": dist},
        "prob_dist": {"labels": p_labels, "values": p_dist},
    }


def load_saved_model_metrics() -> dict:
    eval_dir = Path(Config.EVAL_DIR)
    feat_dir = Path(Config.FEATURE_ANALYSIS_DIR)
    plot_dir = Path(Config.BASE_DIR if hasattr(Config, "BASE_DIR") else eval_dir.parent) / "frontend" / "static" / "images" / "eval"

    metrics_path = eval_dir / "model_metrics.json"
    metrics = None
    if metrics_path.exists():
        try:
            metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        except Exception:
            metrics = None

    classification_report = []
    cr_path = eval_dir / "classification_report.csv"
    if cr_path.exists():
        try:
            df_cr = pd.read_csv(cr_path)
            first_col = str(df_cr.columns[0])
            for _, row in df_cr.iterrows():
                classification_report.append({
                    "label": str(row[first_col]),
                    "precision": round(float(row["precision"]), 4),
                    "recall": round(float(row["recall"]), 4),
                    "f1_score": round(float(row["f1-score"]), 4),
                    "support": round(float(row["support"]), 4),
                })
        except Exception:
            classification_report = []

    feature_importance = []
    fi_path = feat_dir / "feature_importance.csv"
    if fi_path.exists():
        try:
            df_fi = pd.read_csv(fi_path).head(10)
            for _, row in df_fi.iterrows():
                feature_importance.append({
                    "feature": str(row["Feature"]),
                    "importance": round(float(row["Importance"]), 6),
                })
        except Exception:
            feature_importance = []

    plot_defs = [
        ("Confusion Matrix", "confusion_matrix.png"),
        ("ROC Curve", "roc_curve.png"),
        ("Precision-Recall Curve", "precision_recall_curve.png"),
        ("Transaction Distribution", "transaction_distribution.png"),
    ]
    plots = [
        {"title": title, "url": f"/static/images/eval/{fname}"}
        for title, fname in plot_defs
        if (plot_dir / fname).is_file()
    ]

    if metrics or classification_report or feature_importance or plots:
        return {
            "source": "saved_eval",
            "metrics": metrics,
            "classification_report": classification_report,
            "feature_importance": feature_importance,
            "plots": plots,
        }

    return {
        "source": "unavailable",
        "metrics": None,
        "classification_report": [],
        "feature_importance": [],
        "plots": [],
        "note": "Place evaluation/model_metrics.json to display saved evaluation metrics.",
    }
