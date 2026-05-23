import re


_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def validate_email(email: str) -> bool:
    return bool(_EMAIL_RE.match(email))


def validate_password(password: str) -> bool:
    """Minimum 8 chars, at least one letter and one digit."""
    if len(password) < 8:
        return False
    has_letter = any(c.isalpha()  for c in password)
    has_digit  = any(c.isdigit() for c in password)
    return has_letter and has_digit
