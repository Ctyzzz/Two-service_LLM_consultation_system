from typing import Any

import httpx

from app.core.config import settings


class OpenRouterError(RuntimeError):
    pass


def _build_headers(api_key: str, site_url: str, app_name: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": site_url,
        "X-Title": app_name,
    }


def _build_payload(prompt: str, model: str) -> dict[str, Any]:
    return {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
    }


def _extract_text(data: dict[str, Any]) -> str:
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise OpenRouterError("OpenRouter response format is invalid") from exc

    if not isinstance(content, str) or not content.strip():
        raise OpenRouterError("OpenRouter returned empty content")

    return content.strip()


async def call_openrouter(
    prompt: str,
    *,
    timeout: float = 30.0,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    site_url: str | None = None,
    app_name: str | None = None,
) -> str:
    resolved_api_key = api_key or settings.openrouter_api_key
    if not resolved_api_key:
        raise OpenRouterError("OPENROUTER_API_KEY is not configured")

    resolved_base_url = (base_url or settings.openrouter_base_url).rstrip("/")
    resolved_model = model or settings.openrouter_model
    resolved_site_url = site_url or settings.openrouter_site_url
    resolved_app_name = app_name or settings.openrouter_app_name

    request_url = f"{resolved_base_url}/chat/completions"
    headers = _build_headers(resolved_api_key, resolved_site_url, resolved_app_name)
    payload = _build_payload(prompt, resolved_model)

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(request_url, headers=headers, json=payload)
    except httpx.HTTPError as exc:
        raise OpenRouterError(f"Network error while calling OpenRouter: {exc}") from exc

    if response.status_code >= 400:
        raise OpenRouterError(f"OpenRouter returned {response.status_code}: {response.text}")

    try:
        body = response.json()
    except ValueError as exc:
        raise OpenRouterError("OpenRouter returned non-JSON response") from exc

    return _extract_text(body)


def call_openrouter_sync(
    prompt: str,
    *,
    timeout: float = 30.0,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    site_url: str | None = None,
    app_name: str | None = None,
) -> str:
    resolved_api_key = api_key or settings.openrouter_api_key
    if not resolved_api_key:
        raise OpenRouterError("OPENROUTER_API_KEY is not configured")

    resolved_base_url = (base_url or settings.openrouter_base_url).rstrip("/")
    resolved_model = model or settings.openrouter_model
    resolved_site_url = site_url or settings.openrouter_site_url
    resolved_app_name = app_name or settings.openrouter_app_name

    request_url = f"{resolved_base_url}/chat/completions"
    headers = _build_headers(resolved_api_key, resolved_site_url, resolved_app_name)
    payload = _build_payload(prompt, resolved_model)

    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.post(request_url, headers=headers, json=payload)
    except httpx.HTTPError as exc:
        raise OpenRouterError(f"Network error while calling OpenRouter: {exc}") from exc

    if response.status_code >= 400:
        raise OpenRouterError(f"OpenRouter returned {response.status_code}: {response.text}")

    try:
        body = response.json()
    except ValueError as exc:
        raise OpenRouterError("OpenRouter returned non-JSON response") from exc

    return _extract_text(body)