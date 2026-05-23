"""
MacroFit — SQLAlchemy Models
All models live here and import `db` from app/__init__.py.
"""

from datetime import datetime, timezone
import uuid
from app import db


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _uuid() -> str:
    return str(uuid.uuid4())

def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------

class User(db.Model):
    __tablename__ = "users"

    id                  = db.Column(db.String(36),  primary_key=True, default=_uuid)
    email               = db.Column(db.String(255), unique=True, nullable=False, index=True)
    username            = db.Column(db.String(80),  unique=True, nullable=False)
    password_hash       = db.Column(db.String(255), nullable=False)
    is_verified         = db.Column(db.Boolean,     default=False)
    is_active           = db.Column(db.Boolean,     default=True)
    is_admin            = db.Column(db.Boolean,     default=False)
    created_at          = db.Column(db.DateTime,    default=_now)
    updated_at          = db.Column(db.DateTime,    default=_now, onupdate=_now)

    # Profile
    first_name          = db.Column(db.String(80))
    last_name           = db.Column(db.String(80))
    date_of_birth       = db.Column(db.Date)
    height_cm           = db.Column(db.Float)
    activity_level      = db.Column(db.String(20))  # sedentary | light | moderate | active | very_active

    # Relationships
    profile             = db.relationship("UserProfile",    back_populates="user", uselist=False, cascade="all, delete-orphan")
    meals               = db.relationship("Meal",           back_populates="user", cascade="all, delete-orphan")
    water_logs          = db.relationship("WaterLog",       back_populates="user", cascade="all, delete-orphan")
    weight_logs         = db.relationship("WeightLog",      back_populates="user", cascade="all, delete-orphan")
    nutrition_goals     = db.relationship("NutritionGoal",  back_populates="user", uselist=False, cascade="all, delete-orphan")
    token_blocklist     = db.relationship("TokenBlocklist",  back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User {self.email}>"


class UserProfile(db.Model):
    __tablename__ = "user_profiles"

    id              = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id         = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, unique=True)
    bio             = db.Column(db.Text)
    avatar_url      = db.Column(db.String(512))
    timezone        = db.Column(db.String(64), default="UTC")
    preferred_units = db.Column(db.String(10),  default="metric")   # metric | imperial
    created_at      = db.Column(db.DateTime,    default=_now)
    updated_at      = db.Column(db.DateTime,    default=_now, onupdate=_now)

    user = db.relationship("User", back_populates="profile")


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------

class EmailVerificationToken(db.Model):
    __tablename__ = "email_verification_tokens"

    id          = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id     = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False)
    token       = db.Column(db.String(255), unique=True, nullable=False, index=True)
    expires_at  = db.Column(db.DateTime, nullable=False)
    used        = db.Column(db.Boolean, default=False)
    created_at  = db.Column(db.DateTime, default=_now)


class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"

    id          = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id     = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False)
    token       = db.Column(db.String(255), unique=True, nullable=False, index=True)
    expires_at  = db.Column(db.DateTime, nullable=False)
    used        = db.Column(db.Boolean, default=False)
    created_at  = db.Column(db.DateTime, default=_now)


class TokenBlocklist(db.Model):
    """Revoked JWT tokens (logout / password-change)."""
    __tablename__ = "token_blocklist"

    id          = db.Column(db.Integer,     primary_key=True)
    jti         = db.Column(db.String(36),  nullable=False, unique=True, index=True)
    token_type  = db.Column(db.String(10),  nullable=False)  # access | refresh
    user_id     = db.Column(db.String(36),  db.ForeignKey("users.id"), nullable=False)
    revoked_at  = db.Column(db.DateTime,    default=_now)

    user = db.relationship("User", back_populates="token_blocklist")


# ---------------------------------------------------------------------------
# Nutrition goals
# ---------------------------------------------------------------------------

class NutritionGoal(db.Model):
    __tablename__ = "nutrition_goals"

    id              = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id         = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, unique=True)
    calories        = db.Column(db.Float,  nullable=False, default=2000)
    protein_g       = db.Column(db.Float,  nullable=False, default=150)
    carbs_g         = db.Column(db.Float,  nullable=False, default=200)
    fat_g           = db.Column(db.Float,  nullable=False, default=65)
    fiber_g         = db.Column(db.Float,  default=25)
    water_ml        = db.Column(db.Float,  default=2500)
    updated_at      = db.Column(db.DateTime, default=_now, onupdate=_now)

    user = db.relationship("User", back_populates="nutrition_goals")


# ---------------------------------------------------------------------------
# Meals & food items
# ---------------------------------------------------------------------------

class Meal(db.Model):
    __tablename__ = "meals"

    id          = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id     = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    name        = db.Column(db.String(255), nullable=False)
    meal_type   = db.Column(db.String(20))   # breakfast | lunch | dinner | snack
    logged_at   = db.Column(db.DateTime,    default=_now)
    notes       = db.Column(db.Text)
    image_url   = db.Column(db.String(512))
    created_at  = db.Column(db.DateTime,    default=_now)

    # Computed totals (denormalised for fast daily aggregation)
    total_calories  = db.Column(db.Float, default=0)
    total_protein_g = db.Column(db.Float, default=0)
    total_carbs_g   = db.Column(db.Float, default=0)
    total_fat_g     = db.Column(db.Float, default=0)
    total_fiber_g   = db.Column(db.Float, default=0)

    user        = db.relationship("User",     back_populates="meals")
    food_items  = db.relationship("FoodItem", back_populates="meal", cascade="all, delete-orphan")
    ai_analysis = db.relationship("AIAnalysisCache", back_populates="meal", uselist=False)


class FoodItem(db.Model):
    __tablename__ = "food_items"

    id              = db.Column(db.String(36), primary_key=True, default=_uuid)
    meal_id         = db.Column(db.String(36), db.ForeignKey("meals.id"), nullable=False, index=True)
    name            = db.Column(db.String(255), nullable=False)
    brand           = db.Column(db.String(255))
    serving_size_g  = db.Column(db.Float,  nullable=False)
    servings        = db.Column(db.Float,  default=1.0)

    # Per-serving macros
    calories        = db.Column(db.Float,  default=0)
    protein_g       = db.Column(db.Float,  default=0)
    carbs_g         = db.Column(db.Float,  default=0)
    fat_g           = db.Column(db.Float,  default=0)
    fiber_g         = db.Column(db.Float,  default=0)
    sugar_g         = db.Column(db.Float,  default=0)
    sodium_mg       = db.Column(db.Float,  default=0)

    # Source
    barcode         = db.Column(db.String(50), index=True)
    source          = db.Column(db.String(20), default="manual")  # manual | ai | barcode | usda

    meal = db.relationship("Meal", back_populates="food_items")


# ---------------------------------------------------------------------------
# Water tracking
# ---------------------------------------------------------------------------

class WaterLog(db.Model):
    __tablename__ = "water_logs"

    id          = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id     = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    amount_ml   = db.Column(db.Float,  nullable=False)
    logged_at   = db.Column(db.DateTime, default=_now)
    notes       = db.Column(db.String(255))

    user = db.relationship("User", back_populates="water_logs")


# ---------------------------------------------------------------------------
# Weight tracking
# ---------------------------------------------------------------------------

class WeightLog(db.Model):
    __tablename__ = "weight_logs"

    id          = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id     = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    weight_kg   = db.Column(db.Float,  nullable=False)
    body_fat_pct= db.Column(db.Float)
    notes       = db.Column(db.String(255))
    logged_at   = db.Column(db.DateTime, default=_now)

    user = db.relationship("User", back_populates="weight_logs")


# ---------------------------------------------------------------------------
# AI analysis cache
# ---------------------------------------------------------------------------

class AIAnalysisCache(db.Model):
    __tablename__ = "ai_analysis_cache"

    id              = db.Column(db.String(36), primary_key=True, default=_uuid)
    cache_key       = db.Column(db.String(255), unique=True, nullable=False, index=True)
    meal_id         = db.Column(db.String(36),  db.ForeignKey("meals.id"), nullable=True)
    prompt_hash     = db.Column(db.String(64),  nullable=False)  # SHA-256 of prompt
    response_json   = db.Column(db.Text,        nullable=False)
    model_used      = db.Column(db.String(80))
    tokens_used     = db.Column(db.Integer)
    created_at      = db.Column(db.DateTime,    default=_now)
    expires_at      = db.Column(db.DateTime,    nullable=False)

    meal = db.relationship("Meal", back_populates="ai_analysis")


# ---------------------------------------------------------------------------
# Weekly nutrition report (materialised summary)
# ---------------------------------------------------------------------------

class WeeklyReport(db.Model):
    __tablename__ = "weekly_reports"

    id                  = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id             = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    week_start          = db.Column(db.Date,  nullable=False)   # Monday
    week_end            = db.Column(db.Date,  nullable=False)   # Sunday

    avg_calories        = db.Column(db.Float, default=0)
    avg_protein_g       = db.Column(db.Float, default=0)
    avg_carbs_g         = db.Column(db.Float, default=0)
    avg_fat_g           = db.Column(db.Float, default=0)
    avg_fiber_g         = db.Column(db.Float, default=0)
    avg_water_ml        = db.Column(db.Float, default=0)

    total_meals_logged  = db.Column(db.Integer, default=0)
    total_water_logs    = db.Column(db.Integer, default=0)
    adherence_pct       = db.Column(db.Float, default=0)   # % of days goals met

    ai_insights         = db.Column(db.Text)   # AI-generated narrative summary
    generated_at        = db.Column(db.DateTime, default=_now)

    __table_args__ = (
        db.UniqueConstraint("user_id", "week_start", name="uq_user_week"),
    )


# ---------------------------------------------------------------------------
# Admin audit log
# ---------------------------------------------------------------------------

class AdminAuditLog(db.Model):
    __tablename__ = "admin_audit_logs"

    id          = db.Column(db.Integer,     primary_key=True)
    admin_id    = db.Column(db.String(36),  db.ForeignKey("users.id"), nullable=False)
    action      = db.Column(db.String(100), nullable=False)
    target_type = db.Column(db.String(50))   # user | meal | report …
    target_id   = db.Column(db.String(36))
    details     = db.Column(db.Text)
    ip_address  = db.Column(db.String(45))
    created_at  = db.Column(db.DateTime,    default=_now)
