"""Check your Groq and Gemini keys and list the models they offer. Run from backend/:

    python -m scripts.check_providers

Pick model names from this list for LLM_MODEL_FAST / LLM_MODEL_SMART in .env.
"""

import httpx

from app.config import get_settings
from app.services.llm import GEMINI_BASE, GROQ_BASE


def list_models(name: str, base: str, key: str) -> None:
    if not key:
        print(f"[skip] {name}: no API key in .env")
        return
    try:
        r = httpx.get(f"{base}/models", headers={"Authorization": f"Bearer {key}"}, timeout=30)
    except httpx.HTTPError as exc:
        print(f"[FAIL] {name}: cannot reach the service ({type(exc).__name__})")
        return
    if r.is_error:
        print(f"[FAIL] {name}: HTTP {r.status_code} {r.text[:150]}")
        return
    ids = sorted(m["id"].removeprefix("models/") for m in r.json().get("data", []))
    print(f"[ok]   {name}: key works, {len(ids)} models")
    for model_id in ids:
        print(f"         {model_id}")


def main() -> None:
    s = get_settings()
    print(f"LLM provider: {s.llm_provider}   Speech provider: {s.asr_provider}\n")
    list_models("Gemini", GEMINI_BASE, s.gemini_api_key)
    print()
    list_models("Groq", GROQ_BASE, s.groq_api_key)


if __name__ == "__main__":
    main()
