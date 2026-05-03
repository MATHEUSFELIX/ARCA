from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from config import get_settings


class AuthService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def issue_access_token(self, *, sub: str, email: str, name: str) -> str:
        now = datetime.now(tz=timezone.utc)
        payload = {
            "sub": sub,
            "email": email,
            "name": name,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=self.settings.auth_token_exp_minutes)).timestamp()),
        }
        return jwt.encode(payload, self.settings.auth_jwt_secret, algorithm=self.settings.auth_algorithm)

    def verify_token(self, token: str) -> dict:
        try:
            return jwt.decode(
                token,
                self.settings.auth_jwt_secret,
                algorithms=[self.settings.auth_algorithm],
            )
        except JWTError as exc:
            raise ValueError("Invalid token") from exc
