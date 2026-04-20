from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt

from app.core.config import settings
from app.core.jwt import decode_and_validate


def test_decode_and_validate_success() -> None:
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": "123",
            "role": "user",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_alg,
    )

    payload = decode_and_validate(token)
    assert payload["sub"] == "123"


def test_decode_and_validate_invalid_token() -> None:
    with pytest.raises(ValueError):
        decode_and_validate("not.a.valid.jwt")