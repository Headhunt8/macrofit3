"""
Auth routes: signup, login, logout, token refresh,
email verification, password reset.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity, get_jwt,
)
from app import db, limiter
from app.models import User, TokenBlocklist, EmailVerificationToken, PasswordResetToken
from app.services.auth_service import AuthService
from app.utils.validators import validate_email, validate_password

auth_bp = Blueprint("auth", __name__)
auth_service = AuthService()


# ── Signup ────────────────────────────────────────────────────────────────────

@auth_bp.post("/signup")
@limiter.limit("10 per hour")
def signup():
    data = request.get_json(silent=True) or {}
    email    = data.get("email", "").strip().lower()
    username = data.get("username", "").strip()
    password = data.get("password", "")

    errors = {}
    if not validate_email(email):
        errors["email"] = "Invalid email address."
    if not validate_password(password):
        errors["password"] = "Password must be ≥ 8 chars with a number and a letter."
    if len(username) < 3:
        errors["username"] = "Username must be at least 3 characters."
    if errors:
        return jsonify({"errors": errors}), 422

    user, error = auth_service.create_user(email, username, password)
    if error:
        return jsonify({"error": error}), 409

    return jsonify({"message": "Account created. Please verify your email."}), 201


# ── Login ─────────────────────────────────────────────────────────────────────

@auth_bp.post("/login")
@limiter.limit("20 per hour")
def login():
    data     = request.get_json(silent=True) or {}
    email    = data.get("email", "").strip().lower()
    password = data.get("password", "")

    user, error = auth_service.authenticate(email, password)
    if error:
        return jsonify({"error": error}), 401

    access_token  = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)

    return jsonify({
        "access_token":  access_token,
        "refresh_token": refresh_token,
        "user": {
            "id":          user.id,
            "email":       user.email,
            "username":    user.username,
            "is_admin":    user.is_admin,
            "is_verified": user.is_verified,
        },
    }), 200


# ── Token refresh ─────────────────────────────────────────────────────────────

@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    user_id      = get_jwt_identity()
    access_token = create_access_token(identity=user_id)
    return jsonify({"access_token": access_token}), 200


# ── Logout ────────────────────────────────────────────────────────────────────

@auth_bp.delete("/logout")
@jwt_required()
def logout():
    jwt_data = get_jwt()
    entry = TokenBlocklist(
        jti=jwt_data["jti"],
        token_type="access",
        user_id=get_jwt_identity(),
    )
    db.session.add(entry)
    db.session.commit()
    return jsonify({"message": "Logged out."}), 200


# ── Email verification ────────────────────────────────────────────────────────

@auth_bp.get("/verify-email/<token>")
def verify_email(token: str):
    ok, error = auth_service.verify_email(token)
    if not ok:
        return jsonify({"error": error}), 400
    return jsonify({"message": "Email verified."}), 200


@auth_bp.post("/resend-verification")
@limiter.limit("5 per hour")
def resend_verification():
    data  = request.get_json(silent=True) or {}
    email = data.get("email", "").strip().lower()
    auth_service.resend_verification(email)          # always 200 to prevent enumeration
    return jsonify({"message": "If that address is registered, a new link has been sent."}), 200


# ── Password reset ────────────────────────────────────────────────────────────

@auth_bp.post("/forgot-password")
@limiter.limit("5 per hour")
def forgot_password():
    data  = request.get_json(silent=True) or {}
    email = data.get("email", "").strip().lower()
    auth_service.send_password_reset(email)
    return jsonify({"message": "If that address is registered, a reset link has been sent."}), 200


@auth_bp.post("/reset-password")
def reset_password():
    data     = request.get_json(silent=True) or {}
    token    = data.get("token", "")
    password = data.get("password", "")

    if not validate_password(password):
        return jsonify({"error": "Password must be ≥ 8 chars with a number and a letter."}), 422

    ok, error = auth_service.reset_password(token, password)
    if not ok:
        return jsonify({"error": error}), 400
    return jsonify({"message": "Password updated."}), 200


# ── Current user profile ──────────────────────────────────────────────────────

@auth_bp.get("/me")
@jwt_required()
def me():
    user = db.session.get(User, get_jwt_identity())
    if not user:
        return jsonify({"error": "User not found."}), 404
    return jsonify({
        "id":            user.id,
        "email":         user.email,
        "username":      user.username,
        "first_name":    user.first_name,
        "last_name":     user.last_name,
        "is_verified":   user.is_verified,
        "is_admin":      user.is_admin,
        "created_at":    user.created_at.isoformat(),
    }), 200


@auth_bp.patch("/me")
@jwt_required()
def update_me():
    user = db.session.get(User, get_jwt_identity())
    data = request.get_json(silent=True) or {}

    allowed = ["first_name", "last_name", "height_cm", "activity_level"]
    for field in allowed:
        if field in data:
            setattr(user, field, data[field])

    db.session.commit()
    return jsonify({"message": "Profile updated."}), 200
