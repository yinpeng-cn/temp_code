from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt
from passlib.hash import bcrypt
from app.config import settings

class JWTService:
    @staticmethod
    def hash_password(raw: str) -> str:
        return bcrypt.hash(raw)

    @staticmethod
    def verify_password(raw: str, hashed: str) -> bool:
        return bcrypt.verify(raw, hashed)

    @staticmethod
    def create_token(sub: str, role: str, extra: Optional[dict] = None) -> str:
        now = datetime.now(tz=timezone.utc)
        payload = {"sub": sub, "role": role, "iat": int(now.timestamp()),
                   "exp": int((now + timedelta(minutes=settings.JWT_EXPIRE_MIN)).timestamp())}
        if extra:
            payload.update(extra)
        return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALG)

    @staticmethod
    def verify_token(token: str) -> dict:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALG])
