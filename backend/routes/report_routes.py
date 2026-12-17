from flask import Blueprint, request, jsonify, session, send_file
from backend.services.report_service import generate_report, list_reports, resolve_report_path
from backend.utils.security import login_required

bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@bp.get("")
@login_required
def index():
    is_admin = session.get("role") == "ADMIN"
    return jsonify({"reports": list_reports(session["user_id"], is_admin=is_admin)})


@bp.post("/generate")
@login_required
def create():
    data = request.get_json(silent=True) or {}
    fmt = (data.get("format") or "pdf").lower()
    if fmt not in ("pdf", "csv"):
        return jsonify({"error": "Format must be 'pdf' or 'csv'"}), 400

    days = data.get("days")
    if days is not None:
        try:
            days = int(days)
            if days <= 0:
                days = None
        except (TypeError, ValueError):
            return jsonify({"error": "Invalid days filter"}), 400

    is_admin = session.get("role") == "ADMIN" and bool(data.get("all_users", False))
    info = generate_report(
        user_id=session["user_id"],
        user_name=session.get("name", "User"),
        fmt=fmt,
        days=days,
        is_admin=is_admin,
    )
    return jsonify({"message": "Report generated", "report": info}), 201


@bp.get("/download/<filename>")
@login_required
def download(filename):
    is_admin = session.get("role") == "ADMIN"
    path = resolve_report_path(filename, session["user_id"], is_admin=is_admin)
    if not path:
        return jsonify({"error": "Report not found"}), 404
    return send_file(path, as_attachment=True, download_name=path.name)


@bp.delete("/<filename>")
@login_required
def remove(filename):
    is_admin = session.get("role") == "ADMIN"
    path = resolve_report_path(filename, session["user_id"], is_admin=is_admin)
    if not path:
        return jsonify({"error": "Report not found"}), 404
    path.unlink()
    return jsonify({"message": "Report deleted"})

