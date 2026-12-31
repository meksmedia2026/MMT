"""Optional wording suggestions from OpenAI. The administrator decides whether to keep them."""
import httpx
from fastapi import HTTPException

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger("enhance")
PROMPT = (
    "You edit website copy for Meks Media Tech (MMT), a Nigerian company that installs solar, inverters, CCTV, "
    "satellite television and electrical wiring. Rewrite the {kind} text the user sends so it is clear, confident "
    "and professional. Keep every fact. Never add facts, figures, prices, guarantees or claims. "
    "Return only the rewritten text."
)


async def improve(text: str, kind: str) -> str:
    settings = get_settings()
    if not settings.openai_api_key:
        raise HTTPException(503, "Wording suggestions need OPENAI_API_KEY on the server")
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                json={
                    "model": settings.openai_model,
                    "messages": [
                        {"role": "system", "content": PROMPT.format(kind=kind)},
                        {"role": "user", "content": text},
                    ],
                },
            )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()
    except (httpx.HTTPError, KeyError, IndexError) as exc:
        log.error("Wording suggestion failed: %s", type(exc).__name__)
        raise HTTPException(502, "The wording service did not answer. Please try again") from exc
