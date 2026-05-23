"""
jwt_helpers.py — Token blocklist check for flask-jwt-extended.
"""

from app import db
from app.models import TokenBlocklist


def check_if_token_revoked(jwt_header, jwt_payload) -> bool:
    jti = jwt_payload["jti"]
    return db.session.query(
        TokenBlocklist.query.filter_by(jti=jti).exists()
    ).scalar()
