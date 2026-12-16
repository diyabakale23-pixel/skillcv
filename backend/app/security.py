from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from .config import get_settings

ALGORITHM = "HS256"
# A valid bcrypt hash used to keep login timing similar when the email doesn't exist.
_DUMMY_HASH = bcrypt.hashpw(b"not-a-real-password", bcrypt.gensalt()).decode()


def hash_password(password: str) -> str:
    # bcrypt only looks at the first 72 bytes; passwords are length-limited in the schema.
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str | None) -> bool:
    # Always run a bcrypt comparison, even for unknown users, so timing doesn't reveal which emails exist.
    target = password_hash or _DUMMY_HASH
    try:
        matches = bcrypt.checkpw(password.encode(), target.encode())
    except ValueError:
        return False
    return matches and password_hash is not None


def create_session_token(user_id: str) -> str:
    s = get_settings()
    now = datetime.now(timezone.utc)
    payload = {"sub": user_id, "iat": now, "exp": now + timedelta(days=s.session_days)}
    return jwt.encode(payload, s.secret_key, algorithm=ALGORITHM)


def decode_session_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, get_settings().secret_key, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
    sub = payload.get("sub")
    return sub if isinstance(sub, str) else None
