"""Play a generated sample through the REAL running app, like a worker would.

    python -m scripts.run_sample cnc03_spindle_alarm [--user ramesh] [--api http://localhost:8000]

It uploads the clips as voice answers (story first, then one clip per follow-up question), lets
the app transcribe and interview, then builds the card and prints it. Needs the API running and
the clips from `python -m scripts.make_samples`.
"""

import argparse
import json
import time
from pathlib import Path

import httpx

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--user")
    ap.add_argument("--api", default="http://localhost:8000")
    args = ap.parse_args()

    story = json.loads((SAMPLES / "hinglish" / "stories.json").read_text("utf-8"))[args.story]
    clips = sorted((SAMPLES / "audio" / args.story).glob("*.wav"))
    headers = {"X-User-Id": args.user or story["expert"]}
    http = httpx.Client(base_url=args.api, headers=headers, timeout=120)

    def call(method: str, path: str, **kw):
        r = http.request(method, path, **kw)
        if r.is_error:
            raise SystemExit(f"{method} {path} -> {r.status_code}: {r.text[:300]}")
        return r.json()

    session = call(
        "POST", "/sessions", json={"machine_id": story["machine"], "card_type": story["type"]}
    )
    sid = session["id"]
    for clip in clips:
        if session["complete"]:
            break
        up = call("POST", f"/sessions/{sid}/upload-url", json={"content_type": "audio/wav"})
        url = up["url"] if up["url"].startswith("http") else args.api + up["url"]
        put = httpx.put(
            url, content=clip.read_bytes(), headers={"Content-Type": "audio/wav"}, timeout=120
        )
        put.raise_for_status()
        session = call("POST", f"/sessions/{sid}/answer", json={"audio_key": up["key"]})
        while session["status"] == "processing":
            time.sleep(1.5)
            session = call("GET", f"/sessions/{sid}")
        if session["status"] == "failed":
            raise SystemExit(f"failed: {session['error']}")
        said = [t["text"] for t in session["turns"] if t["who"] == "expert"][-1]
        print(f"\n[{clip.name}] heard: {said}")
        print(f"   progress {session['progress_done']}/{session['progress_total']}")
        if session["question"]:
            print(f"   AI asks: {session['question']}")

    card_id = call("POST", f"/sessions/{sid}/finish")["card_id"]
    card = call("GET", f"/cards/{card_id}")
    print(f"\n=== CARD {card_id} ({card['status']}) ===")
    print(json.dumps(card["body"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
