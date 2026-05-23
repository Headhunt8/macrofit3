"""
AuthService — business logic for signup, login, email verification,
password reset.
"""

import secrets
from datetime import datetime, timedelta, timezone
from werkzeug.security import generate_password_hash, check_password_hash

from app import db, mail
from app.models import User, UserProfile, NutritionGoal, EmailVerificationToken, PasswordResetToken
from flask_mail import Message
from flask import current_app


class AuthService:

    # ── Create user ────────────────────────────────────────────────────────────

    def create_user(self, email: str, username: str, password: str):
        if User.query.filter_by(email=email).first():
            return None, "An account with that email already exists."
        if User.query.filter_by(username=username).first():
            return None, "Username is already taken."

        user = User(
            email=email,
            username=username,
            password_hash=generate_password_hash(password),
        )
        db.session.add(user)
        db.session.flush()   # get user.id before commit

        # Default profile, goals
        db.session.add(UserProfile(user_id=user.id))
        db.session.add(NutritionGoal(user_id=user.id))

        db.session.commit()
        self._send_verification_email(user)
        return user, None

    # ── Authenticate ───────────────────────────────────────────────────────────

    def authenticate(self, email: str, password: str):
        user = User.query.filter_by(email=email).first()
        if not user or not check_password_hash(user.password_hash, password):
            return None, "Invalid email or password."
        if not user.is_active:
            return None, "Account is deactivated."
        return user, None

    # ── Email verification ─────────────────────────────────────────────────────

    def verify_email(self, token: str):
        record = EmailVerificationToken.query.filter_by(token=token, used=False).first()
        if not record:
            return False, "Invalid or expired token."
        if record.expires_at < datetime.now(timezone.utc):
            return False, "Token has expired."

        user = db.session.get(User, record.user_id)
        user.is_verified = True
        record.used = True
        db.session.commit()
        return True, None

    def resend_verification(self, email: str):
        user = User.query.filter_by(email=email, is_verified=False).first()
        if user:
            self._send_verification_email(user)

    def _send_verification_email(self, user: User):
        token  = secrets.token_urlsafe(32)
        expiry = datetime.now(timezone.utc) + timedelta(hours=24)
        record = EmailVerificationToken(user_id=user.id, token=token, expires_at=expiry)
        db.session.add(record)
        db.session.commit()

        verify_url = f"{current_app.config.get('FRONTEND_URL', 'http://localhost:3000')}/verify-email/{token}"
        msg = Message(
            subject="Verify your MacroFit account",
            recipients=[user.email],
            body=f"Hi {user.username},\n\nVerify your email:\n{verify_url}\n\nLink expires in 24 hours.",
        )
        try:
            mail.send(msg)
        except Exception as e:
            current_app.logger.warning(f"Failed to send verification email: {e}")

    # ── Password reset ─────────────────────────────────────────────────────────

    def send_password_reset(self, email: str):
        user = User.query.filter_by(email=email).first()
        if not user:
            return

        token  = secrets.token_urlsafe(32)
        expiry = datetime.now(timezone.utc) + timedelta(hours=1)
        record = PasswordResetToken(user_id=user.id, token=token, expires_at=expiry)
        db.session.add(record)
        db.session.commit()

        reset_url = f"{current_app.config.get('FRONTEND_URL', 'http://localhost:3000')}/reset-password/{token}"
        msg = Message(
            subject="Reset your MacroFit password",
            recipients=[user.email],
            body=f"Reset your password:\n{reset_url}\n\nExpires in 1 hour.",
        )
        try:
            mail.send(msg)
        except Exception as e:
            current_app.logger.warning(f"Failed to send reset email: {e}")

    def reset_password(self, token: str, new_password: str):
        record = PasswordResetToken.query.filter_by(token=token, used=False).first()
        if not record or record.expires_at < datetime.now(timezone.utc):
            return False, "Invalid or expired token."

        user = db.session.get(User, record.user_id)
        user.password_hash = generate_password_hash(new_password)
        record.used = True
        db.session.commit()
        return True, None
