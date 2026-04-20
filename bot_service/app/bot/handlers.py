from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from app.core.jwt import decode_and_validate
from app.infra.redis import get_redis

router = Router()
TOKEN_KEY_PREFIX = "token:"


class _LLMTaskProxy:
    def delay(self, *, tg_chat_id: int, prompt: str):
        from app.tasks.llm_tasks import llm_request as celery_task

        return celery_task.delay(tg_chat_id=tg_chat_id, prompt=prompt)


llm_request = _LLMTaskProxy()


def _token_key(user_id: int) -> str:
    return f"{TOKEN_KEY_PREFIX}{user_id}"


@router.message(CommandStart())
async def start_command(message: Message) -> None:
    await message.answer(
        "This bot gives LLM access via JWT. "
        "Send your token first: /token <JWT>."
    )


async def handle_token_command(message: Message, redis_client=None) -> None:
    text = (message.text or "").strip()
    parts = text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Usage: /token <JWT>")
        return

    token = parts[1].strip()
    try:
        decode_and_validate(token)
    except ValueError:
        await message.answer("Token is invalid or expired. Get a new token from Auth Service.")
        return

    if not message.from_user:
        await message.answer("Cannot identify Telegram user id.")
        return

    redis_instance = redis_client or get_redis()
    await redis_instance.set(_token_key(message.from_user.id), token)
    await message.answer("Token saved. You can now send prompts to the model.")


@router.message(Command("token"))
async def token_command(message: Message) -> None:
    await handle_token_command(message)


async def handle_text_message(message: Message, redis_client=None) -> None:
    if not message.text:
        return

    if message.text.startswith("/"):
        return

    if not message.from_user or not message.chat:
        await message.answer("Cannot process message: missing user metadata.")
        return

    redis_instance = redis_client or get_redis()
    redis_key = _token_key(message.from_user.id)
    token = await redis_instance.get(redis_key)

    if not token:
        await message.answer(
            "No token found. Authorize in Auth Service and send /token <JWT>."
        )
        return

    try:
        payload = decode_and_validate(token)
        if "sub" not in payload:
            raise ValueError("Token payload missing 'sub'")
    except ValueError:
        await redis_instance.delete(redis_key)
        await message.answer(
            "Token is invalid or expired. Re-authorize in Auth Service and send /token <JWT>."
        )
        return

    llm_request.delay(tg_chat_id=message.chat.id, prompt=message.text)
    await message.answer("Request accepted. The answer will arrive in the next message.")


@router.message()
async def text_message_handler(message: Message) -> None:
    await handle_text_message(message)