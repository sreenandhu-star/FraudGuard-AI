from flask import Blueprint, request, jsonify, session
from backend.extensions import db
from backend.models import User
from backend.utils.validators import is_valid_email, password_strength

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    pw = data.get("password") or ""
    pw2 = data.get("confirm_password") or ""

    if not name or len(name) < 2:
        return jsonify({"error": "Full name is required"}), 400
    if not is_valid_email(email):
        return jsonify({"error": "Invalid email"}), 400
    if pw != pw2:
        return jsonify({"error": "Passwords do not match"}), 400
    if password_strength(pw) == "weak":
        return jsonify({"error": "Password too weak (min 8 chars, mix cases/numbers)"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    user = User(full_name=name, email=email, role="USER", status="active")
    user.set_password(pw)
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "Registration successful", "user": user.to_dict()}), 201


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    pw = data.get("password") or ""
    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(pw):
        return jsonify({"error": "Invalid email or password"}), 401
    if user.status != "active":
        return jsonify({"error": "Account disabled. Contact admin."}), 403

    session.clear()
    session["user_id"] = user.id
    session["role"] = user.role
    session["email"] = user.email
    session["name"] = user.full_name
    return jsonify({"message": "Login successful", "user": user.to_dict()})


@bp.post("/logout")
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})


@bp.get("/me")
def me():
    if "user_id" not in session:
        return jsonify({"user": None}), 200
    user = db.session.get(User, session["user_id"])
    if not user or user.status != "active":
        session.clear()
        return jsonify({"user": None}), 200
    return jsonify({"user": user.to_dict()})

