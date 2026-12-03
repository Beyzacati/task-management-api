from pwdlib import PasswordHash

from datetime import datetime, timedelta, timezone

import jwt
from database import settings
from jwt.exceptions import InvalidTokenError

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)

def create_access_token(user_id: int) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes = settings.access_token_expire_minutes
    )


    payload = {
        "sub": str(user_id),
        "exp": expires_at,
    }

    return jwt.encode(
        payload,
        settings.jwt_secret,
        algorithm="HS256",
    )

def decode_access_token(token: str) -> int:
    payload = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=["HS256"],
        options={"require": ["sub", "exp"]},
    )

    user_id = payload["sub"]

    if not isinstance(user_id, str) or not user_id.isdecimal():
        raise InvalidTokenError("Geçersiz kullanıcı kimliği.")

    user_id = int(user_id)

    if user_id < 1:
        raise InvalidTokenError("Geçersiz kullanıcı kimliği.")

    return user_id