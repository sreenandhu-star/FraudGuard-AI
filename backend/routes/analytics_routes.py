from flask import Blueprint, jsonify, session
from backend.services.analytics_service import get_analytics_summary, load_saved_model_metrics
from backend.utils.security import login_required

bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@bp.get("/stats")
@login_required
def stats():
    return jsonify(get_analytics_summary(user_id=session["user_id"]))


@bp.get("/model")
@login_required
def model_metrics():
    return jsonify(load_saved_model_metrics())

