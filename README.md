[README.md](https://github.com/user-attachments/files/28167899/README.md)
# MacroFit — Flask Backend

AI-powered nutrition tracking API.

---

## Stack

| Layer | Technology |
|-------|-----------|
| Framework | Flask 3 |
| ORM | SQLAlchemy 3 |
| Database | SQLite (swap to Postgres for prod) |
| Auth | JWT (flask-jwt-extended) |
| Email | Flask-Mail |
| AI | Anthropic Claude |
| Rate limiting | Flask-Limiter |

---

## Quick start

```bash
cp .env.example .env          # fill in your secrets
pip install -r requirements.txt
python run.py
```

---

## Project structure

```
macrofit/
├── run.py                      # Entry point
├── requirements.txt
├── .env.example
├── config/
│   └── settings.py             # Dev / Test / Prod configs
└── app/
    ├── __init__.py             # App factory + extension init
    ├── models/
    │   └── __init__.py         # All SQLAlchemy models
    ├── routes/
    │   ├── auth.py             # /api/auth/*
    │   ├── meals.py            # /api/meals/*
    │   ├── macros.py           # /api/macros/*
    │   ├── water.py            # /api/water/*
    │   ├── weight.py           # /api/weight/*
    │   ├── reports.py          # /api/reports/*
    │   ├── ai.py               # /api/ai/*
    │   └── admin.py            # /api/admin/*
    ├── services/
    │   ├── auth_service.py
    │   ├── meal_service.py
    │   ├── ai_service.py
    │   └── report_service.py
    └── utils/
        ├── jwt_helpers.py
        └── validators.py
```

---

## API Routes

### Auth  `/api/auth`

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/signup` | – | Register a new user |
| POST | `/login` | – | Login, receive tokens |
| POST | `/refresh` | Refresh JWT | Get a new access token |
| DELETE | `/logout` | JWT | Revoke access token |
| GET | `/verify-email/<token>` | – | Verify email address |
| POST | `/resend-verification` | – | Re-send verification email |
| POST | `/forgot-password` | – | Request password reset |
| POST | `/reset-password` | – | Submit new password |
| GET | `/me` | JWT | Get current user |
| PATCH | `/me` | JWT | Update profile fields |

### Meals  `/api/meals`

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | List meals for a date (`?date=YYYY-MM-DD`) |
| POST | `/` | Log a new meal (with optional food items) |
| GET | `/<id>` | Get a single meal |
| PATCH | `/<id>` | Update meal metadata |
| DELETE | `/<id>` | Delete a meal |
| POST | `/<id>/items` | Add a food item to a meal |
| DELETE | `/<id>/items/<item_id>` | Remove a food item |
| GET | `/summary/daily` | Macro totals for the day |

### Macros  `/api/macros`

| Method | Path | Description |
|--------|------|-------------|
| GET | `/goals` | Retrieve nutrition goals |
| PUT | `/goals` | Create or update nutrition goals |

### Water  `/api/water`

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | List water entries for a date |
| POST | `/` | Log water intake (`amount_ml`) |
| DELETE | `/<id>` | Delete an entry |

### Weight  `/api/weight`

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Recent weight logs (`?limit=30`) |
| POST | `/` | Log a weight entry |
| DELETE | `/<id>` | Delete an entry |

### Reports  `/api/reports`

| Method | Path | Description |
|--------|------|-------------|
| GET | `/weekly` | Get (or generate) weekly report |
| GET | `/weekly/history` | List past weekly reports |

### AI  `/api/ai`

| Method | Path | Rate limit | Description |
|--------|------|-----------|-------------|
| POST | `/analyze-meal` | 30/hr | Analyse meal description or image |
| POST | `/generate-insights` | 10/hr | AI weekly nutrition insights |

### Admin  `/api/admin`  *(admin JWT required)*

| Method | Path | Description |
|--------|------|-------------|
| GET | `/stats` | Dashboard counts |
| GET | `/users` | Paginated user list |
| PATCH | `/users/<id>` | Toggle active / admin / verified |
| DELETE | `/users/<id>` | Delete user |
| DELETE | `/ai-cache` | Purge AI response cache |
| GET | `/audit-log` | Admin action history |

---

## Database models

| Model | Key fields |
|-------|-----------|
| `User` | id, email, username, password_hash, is_verified, is_admin |
| `UserProfile` | timezone, preferred_units, avatar_url |
| `NutritionGoal` | calories, protein_g, carbs_g, fat_g, fiber_g, water_ml |
| `Meal` | name, meal_type, logged_at, total_* (denormalised) |
| `FoodItem` | name, serving_size_g, servings, calories, protein_g, carbs_g, fat_g |
| `WaterLog` | amount_ml, logged_at |
| `WeightLog` | weight_kg, body_fat_pct, logged_at |
| `AIAnalysisCache` | cache_key, prompt_hash, response_json, expires_at |
| `WeeklyReport` | week_start, avg_*, adherence_pct, ai_insights |
| `EmailVerificationToken` | token, expires_at, used |
| `PasswordResetToken` | token, expires_at, used |
| `TokenBlocklist` | jti (revoked JWTs) |
| `AdminAuditLog` | admin_id, action, target_type, target_id |

---

## Authentication flow

```
POST /api/auth/signup   →  user created, verification email sent
GET  /verify-email/<t>  →  is_verified = true
POST /api/auth/login    →  { access_token, refresh_token }
     Authorization: Bearer <access_token>   (on every protected request)
POST /api/auth/refresh  →  new access_token   (use refresh_token)
DELETE /api/auth/logout →  JTI added to blocklist
```

Access tokens expire in **1 hour**. Refresh tokens expire in **30 days**.
