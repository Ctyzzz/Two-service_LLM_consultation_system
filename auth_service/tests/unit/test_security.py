from app.core.security import create_access_token, decode_token, hash_password, verify_password


def test_hash_password_and_verify() -> None:
    password = "super_secret_123"
    password_hash = hash_password(password)

    assert password_hash != password
    assert verify_password(password, password_hash)
    assert not verify_password("wrong_password", password_hash)


def test_create_and_decode_token_contains_required_claims() -> None:
    token = create_access_token(subject="42", role="user", expires_minutes=5)
    payload = decode_token(token)

    assert payload["sub"] == "42"
    assert payload["role"] == "user"
    assert "iat" in payload
    assert "exp" in payload