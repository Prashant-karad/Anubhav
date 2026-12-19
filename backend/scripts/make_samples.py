"""Turn the Hinglish stories in samples/hinglish/stories.json into voice clips (Sarvam TTS).

    python -m scripts.make_samples            # all stories
    python -m scripts.make_samples --audition # the same line in 4 voices, to pick one
    python -m scripts.make_samples cnc03      # only stories whose id contains "cnc03"

Output: samples/audio/<story>/<clip>.wav. These are synthetic voices for testing the pipeline;
real recordings of your own people are always better for the final demo.
"""

import base64
import json
import sys
import time
from pathlib import Path

import httpx

from app.config import get_settings

ROOT = Path(__file__).resolve().parents[1] / "samples"
URL = "https://api.sarvam.ai/text-to-speech"


def synthesize(client: httpx.Client, key: str, text: str, speaker: str, pace: float) -> bytes:
    for attempt in range(4):
        r = client.post(
            URL,
            headers={"api-subscription-key": key},
            json={
                "text": text,
                "language_code": "hi-IN",
                "model": "bulbul:v3",
                "speaker": speaker,
                "pace": pace,
                "speech_sample_rate": 24000,
                # a bit more variation than the default 0.6, so it sounds less read-out
                "temperature": 0.85,
                "enable_preprocessing": True,
            },
        )
        if r.status_code == 429:
            time.sleep(2 * (attempt + 1))
            continue
        if r.is_error:
            raise SystemExit(
                f"Sarvam error {r.status_code}: {r.text[:300]}"
            )  # never includes the key
        return base64.b64decode(r.json()["audios"][0])
    raise SystemExit("Sarvam is rate limiting; try again in a minute")


def main() -> None:
    key = get_settings().sarvam_api_key
    if not key:
        raise SystemExit("SARVAM_API_KEY is empty in .env")
    args = [a for a in sys.argv[1:] if a != "--audition"]
    only = args[0] if args else ""
    stories = json.loads((ROOT / "hinglish" / "stories.json").read_text(encoding="utf-8"))
    with httpx.Client(timeout=60) as client:
        if "--audition" in sys.argv:  # one line in several voices, so a person can choose
            out = ROOT / "audio" / "audition"
            out.mkdir(parents=True, exist_ok=True)
            line = stories["cnc03_spindle_alarm"]["clips"]["1_story"]
            for voice in ("shubh", "amit", "ratan", "mohit"):
                (out / f"{voice}.wav").write_bytes(synthesize(client, key, line, voice, 0.97))
                print(f"audition/{voice}.wav")
            return
        for story_id, story in stories.items():
            if only not in story_id:
                continue
            out = ROOT / "audio" / story_id
            out.mkdir(parents=True, exist_ok=True)
            for clip, text in story["clips"].items():
                wav = synthesize(client, key, text, story["speaker"], story["pace"])
                (out / f"{clip}.wav").write_bytes(wav)
                print(f"{story_id}/{clip}.wav  {len(wav) // 1024} KB")


if __name__ == "__main__":
    main()
