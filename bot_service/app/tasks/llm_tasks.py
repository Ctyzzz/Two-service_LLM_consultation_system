import logging

import httpx

from app.core.config import settings
from app.infra.celery_app import celery_app
from app.services.openrouter_client import OpenRouterError, call_openrouter_sync

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.llm_tasks.llm_request")
def llm_request(tg_chat_id: int, prompt: str) -> str:
    try:
        llm_answer = call_openrouter_sync(prompt)
    except OpenRouterError as exc:
        llm_answer = f"Ошибка LLM: {exc}"

    _send_telegram_message(tg_chat_id=tg_chat_id, text=llm_answer)
    return llm_answer


def _send_telegram_message(*, tg_chat_id: int, text: str) -> None:
    if not settings.telegram_bot_token:
        logger.warning("TELEGRAM_BOT_TOKEN is not configured, skip message delivery")
        return

    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    payload = {"chat_id": tg_chat_id, "text": text}

    try:
        with httpx.Client(timeout=20.0) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
    except httpx.HTTPError:
        logger.exception("Failed to send Telegram message from Celery worker")