from functools import wraps
from flask import session, jsonify, redirect, request, abort


def login_required(view):
    @wraps(view)
    def wrapper(*a, **k):
        if "user_id" not in session:
            if request.path.startswith("/api"):
                return jsonify({"error": "Authentication required"}), 401
            return redirect("/login")
        return view(*a, **k)
    return wrapper


def admin_required(view):
    @wraps(view)
    def wrapper(*a, **k):
        if "user_id" not in session:
            if request.path.startswith("/api"):
                return jsonify({"error": "Authentication required"}), 401
            return redirect("/login")
        if session.get("role") != "ADMIN":
            if request.path.startswith("/api"):
                return jsonify({"error": "Admin only"}), 403
            abort(403)
        return view(*a, **k)
    return wrapper

