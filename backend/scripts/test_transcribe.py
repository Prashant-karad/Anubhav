"""Upload an audio file, transcribe it, print the result. Run from backend/:

python -m scripts.test_transcribe path/to/recording.m4a
"""

import sys
import time
import uuid
from pathlib import Path

from app.services.asr import make_asr
from app.services.storage import Storage


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("usage: python -m scripts.test_transcribe <audio file>")
    path = Path(sys.argv[1])
    key = f"test/{uuid.uuid4().hex}{path.suffix}"
    job = f"test-{uuid.uuid4().hex[:12]}"

    Storage().put_bytes(key, path.read_bytes(), "application/octet-stream")
    started = time.monotonic()
    asr = make_asr()
    asr.start(job, key)
    transcript = asr.wait(job)
    print(f"Language: {transcript.language}   Took: {time.monotonic() - started:.0f}s")
    print(transcript.text)


if __name__ == "__main__":
    main()
