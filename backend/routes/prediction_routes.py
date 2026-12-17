import io
import uuid
import json
from typing import Any
import pandas as pd
from flask import Blueprint, request, jsonify, session, send_file
from backend.extensions import db
from backend.models import Transaction
from backend.services.model_service import model_service, ModelLoadError
from backend.services.fraud_service import (
    classify_risk,
    describe_prediction,
    explain_prediction,
    detect_anomalies,
)
from backend.utils.security import login_required

bp = Blueprint("prediction", __name__, url_prefix="/api/prediction")


def _build_transaction(
    uid: int, amount: float, feat_row: dict[str, Any], result: dict[str, Any]
) -> Transaction:
    tid = "TXN-" + uuid.uuid4().hex[:12].upper()
    risk = classify_risk(result["fraud_probability"])
    return Transaction(
        transaction_id=tid,
        user_id=uid,
        transaction_amount=float(amount),
        prediction=result["prediction"],
        fraud_probability=result["fraud_probability"],
        risk_level=risk,
        features_json=json.dumps(feat_row),
    )


def _parse_and_predict_csv():
    try:
        model_service.ensure_loaded()
    except ModelLoadError as e:
        return None, None, None, (jsonify({"error": str(e)}), 503)

    if "file" not in request.files:
        return None, None, None, (jsonify({"error": "No file uploaded"}), 400)
    f = request.files["file"]
    if not f or not f.filename or not f.filename.lower().endswith(".csv"):
        return None, None, None, (jsonify({"error": "Only .csv files allowed"}), 400)

    try:
        df = pd.read_csv(io.BytesIO(f.read()))
    except Exception as e:
        return None, None, None, (jsonify({"error": f"CSV read failed: {e}"}), 400)

    missing = [c for c in model_service.features if c not in df.columns]
    if missing:
        return None, None, None, (jsonify({"error": f"Missing columns: {missing}"}), 400)

    ordered_df = pd.DataFrame(df[model_service.features])
    if ordered_df.empty:
        return None, None, None, (jsonify({"error": "CSV contains no data rows"}), 400)
    if ordered_df.isnull().any().any():
        return None, None, None, (jsonify({"error": "CSV contains missing values"}), 400)

    rows: list[dict[str, Any]] = [
        {str(k): v for k, v in rec.items()}
        for rec in ordered_df.to_dict(orient="records")
    ]
    try:
        results = model_service.predict_many(rows)
    except Exception as e:
        return None, None, None, (jsonify({"error": str(e)}), 400)

    return ordered_df, rows, results, None


@bp.get("/meta")
@login_required
def meta():
    try:
        model_service.ensure_loaded()
        return jsonify({"loaded": True, "meta": model_service.meta})
    except ModelLoadError as e:
        return jsonify({"loaded": False, "error": str(e)}), 503


@bp.post("/single")
@login_required
def single():
    data = request.get_json(silent=True) or {}
    features = data.get("features") or {}
    if not isinstance(features, dict):
        return jsonify({"error": "Invalid features payload"}), 400
    try:
        amount = float(features.get("Amount", 0.0))
    except Exception:
        amount = 0.0

    try:
        result = model_service.predict_one(features)
    except ModelLoadError as e:
        return jsonify({"error": str(e)}), 503
    except Exception as e:
        return jsonify({"error": str(e)}), 400

    uid = int(session["user_id"])
    anomalies = detect_anomalies(uid, features, amount)
    t = _build_transaction(uid, amount, features, result)
    db.session.add(t)
    db.session.commit()

    summary = describe_prediction(t.fraud_probability, t.risk_level)
    factors = explain_prediction(features, t.fraud_probability, top_k=5)

    return jsonify({
        "result": t.to_dict(),
        "summary": summary,
        "factors": factors,
        "anomalies": anomalies,
    })


@bp.get("/template")
@login_required
def template():
    try:
        model_service.ensure_loaded()
    except ModelLoadError:
        pass
    cols = model_service.features
    buf = io.StringIO()
    buf.write(",".join(cols) + "\n")
    return send_file(
        io.BytesIO(buf.getvalue().encode("utf-8")),
        mimetype="text/csv",
        as_attachment=True,
        download_name="fraud_template.csv",
    )


@bp.post("/batch")
@login_required
def batch():
    df, rows, results, err_resp = _parse_and_predict_csv()
    if err_resp is not None or df is None or rows is None or results is None:
        return err_resp

    uid = int(session["user_id"])
    txns = [
        _build_transaction(uid, float(row.get("Amount", 0.0)), row, res)
        for row, res in zip(rows, results)
    ]
    db.session.add_all(txns)
    db.session.commit()

    out_df = df.copy()
    out_df["prediction"] = [r["prediction"] for r in results]
    out_df["fraud_probability"] = [r["fraud_probability"] for r in results]
    out_df["risk_level"] = [classify_risk(r["fraud_probability"]) for r in results]

    return jsonify({
        "count": len(txns),
        "results": [t.to_dict() for t in txns],
        "csv_preview": out_df.head(10).to_dict(orient="records"),
    })


@bp.post("/batch/download")
@login_required
def batch_download():
    df, rows, results, err_resp = _parse_and_predict_csv()
    if err_resp is not None or df is None or rows is None or results is None:
        return err_resp

    out_df = df.copy()
    out_df["prediction"] = [r["prediction"] for r in results]
    out_df["fraud_probability"] = [r["fraud_probability"] for r in results]
    out_df["risk_level"] = [classify_risk(r["fraud_probability"]) for r in results]

    buf = io.StringIO()
    out_df.to_csv(buf, index=False)
    return send_file(
        io.BytesIO(buf.getvalue().encode("utf-8")),
        mimetype="text/csv",
        as_attachment=True,
        download_name="batch_results.csv",
    )


@bp.get("/sample")
@login_required
def sample():
    try:
        model_service.ensure_loaded()
    except ModelLoadError:
        pass

    means = getattr(model_service.scaler, "mean_", None)
    if means is not None and len(means) == len(model_service.features):
        row = {f: round(float(m), 4) for f, m in zip(model_service.features, means)}
    else:
        row = {f: 0.0 for f in model_service.features}
        if "Amount" in row:
            row["Amount"] = 100.0
        if "Time" in row:
            row["Time"] = 0.0
    return jsonify({"sample": row})
