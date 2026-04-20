import pytest
import respx
from httpx import Response

from app.services.openrouter_client import call_openrouter


@pytest.mark.asyncio
@respx.mock
async def test_call_openrouter_success() -> None:
    route = respx.post("https://openrouter.ai/api/v1/chat/completions").mock(
        return_value=Response(
            status_code=200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": "Тестовый ответ модели",
                        }
                    }
                ]
            },
        )
    )

    result = await call_openrouter(
        "Тестовый промпт",
        api_key="test-key",
        base_url="https://openrouter.ai/api/v1",
        model="stepfun/step-3.5-flash:free",
        site_url="https://example.com",
        app_name="bot-service",
    )

    assert route.called
    assert result == "Тестовый ответ модели"