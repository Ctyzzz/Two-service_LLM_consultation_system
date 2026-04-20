from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from jose import jwt

from app.bot import handlers
from app.core.config import settings


class FakeMessage:
    def __init__(self, text: str, user_id: int = 1001, chat_id: int = 2001) -> None:
        self.text = text
        self.from_user = SimpleNamespace(id=user_id)
        self.chat = SimpleNamespace(id=chat_id)
        self.answer = AsyncMock()


def create_valid_token(sub: str = "777") -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": sub,
        "role": "user",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=30)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_alg)


@pytest.mark.asyncio
async def test_token_command_stores_token(fake_redis, mocker) -> None:
    mocker.patch("app.bot.handlers.get_redis", return_value=fake_redis)
    message = FakeMessage(f"/token {create_valid_token()}", user_id=950027, chat_id=950027)

    await handlers.handle_token_command(message)

    saved_token = await fake_redis.get("token:950027")
    assert saved_token is not None
    message.answer.assert_awaited_once()


@pytest.mark.asyncio
async def test_text_without_token_does_not_call_celery(fake_redis, mocker) -> None:
    mocker.patch("app.bot.handlers.get_redis", return_value=fake_redis)
    delay_mock = mocker.patch("app.bot.handlers.llm_request.delay")
    message = FakeMessage("Привет, бот", user_id=910001, chat_id=910001)

    await handlers.handle_text_message(message)

    delay_mock.assert_not_called()
    message.answer.assert_awaited_once()


@pytest.mark.asyncio
async def test_text_with_valid_token_calls_celery(fake_redis, mocker) -> None:
    token = create_valid_token(sub="910002")
    await fake_redis.set("token:910002", token)

    mocker.patch("app.bot.handlers.get_redis", return_value=fake_redis)
    delay_mock = mocker.patch("app.bot.handlers.llm_request.delay")
    message = FakeMessage("Напиши годы жизни Толстого", user_id=910002, chat_id=910002)

    await handlers.handle_text_message(message)

    delay_mock.assert_called_once_with(
        tg_chat_id=910002,
        prompt="Напиши годы жизни Толстого",
    )
    message.answer.assert_awaited_once()