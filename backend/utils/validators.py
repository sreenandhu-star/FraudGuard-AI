import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email(email: str) -> bool:
    return bool(email and EMAIL_RE.match(email))


def password_strength(pw: str) -> str:
    if not pw or len(pw) < 8:
        return "weak"
    score = sum([
        bool(re.search(r"[A-Z]", pw)),
        bool(re.search(r"[a-z]", pw)),
        bool(re.search(r"\d", pw)),
        bool(re.search(r"[^A-Za-z0-9]", pw)),
    ])
    return "strong" if score >= 3 else "medium"

