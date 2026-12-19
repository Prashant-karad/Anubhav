"""Make a picture with Gemini, e.g. for a demo slide. Needs a paid GEMINI_API_KEY.

    python -m scripts.make_image "a dusty electric motor in a small Indian workshop" motor.png

AI pictures are for illustration only: never present one as a photo of a real machine or repair.
"""

import base64
import sys
from pathlib import Path

import httpx

from app.config import get_settings

URL = "https://generativelanguage.googleapis.com/v1beta/interactions"


def main() -> None:
    s = get_settings()
    if len(sys.argv) != 3:
        raise SystemExit('usage: python -m scripts.make_image "description" out.png')
    if not s.gemini_api_key:
        raise SystemExit("GEMINI_API_KEY is empty in .env")
    r = httpx.post(
        URL,
        headers={"x-goog-api-key": s.gemini_api_key, "Api-Revision": "2026-05-20"},
        json={"model": s.gemini_image_model, "input": [{"type": "text", "text": sys.argv[1]}]},
        timeout=180,
    )
    if r.is_error:
        raise SystemExit(f"Gemini error {r.status_code}: {r.text[:300]}")
    for step in r.json().get("steps", []):
        for part in step.get("content", []) if step.get("type") == "model_output" else []:
            if part.get("type") == "image":
                Path(sys.argv[2]).write_bytes(base64.b64decode(part["data"]))
                print("saved", sys.argv[2])
                return
    raise SystemExit("no picture in the reply")


if __name__ == "__main__":
    main()
