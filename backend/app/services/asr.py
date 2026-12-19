"""Speech to text with Amazon Transcribe (batch jobs, language auto-detected)."""

import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import boto3
import httpx

from app.config import Settings, get_settings
from app.services.storage import Storage, make_storage


class TranscriptionError(RuntimeError):
    pass


@dataclass
class Word:
    text: str
    start: float
    end: float


@dataclass
class Transcript:
    text: str
    language: str
    words: list[Word] = field(default_factory=list)

    def time_of(self, phrase: str) -> float | None:
        """Start time (seconds) of the first word of `phrase`, for tap-to-play source audio."""
        first = phrase.split()[0] if phrase.split() else ""
        for w in self.words:
            if w.text == first:
                return w.start
        return None


def parse_transcribe_output(raw: dict) -> Transcript:
    """Convert Transcribe's JSON output into our Transcript."""
    results = raw["results"]
    text = results["transcripts"][0]["transcript"] if results["transcripts"] else ""
    words = [
        Word(
            text=item["alternatives"][0]["content"],
            start=float(item["start_time"]),
            end=float(item["end_time"]),
        )
        for item in results.get("items", [])
        if item["type"] == "pronunciation"
    ]
    return Transcript(text=text, language=results.get("language_code", ""), words=words)


class ASR(ABC):
    """Speech to text. start() begins a job, poll() checks it once (never sleeps)."""

    @abstractmethod
    def start(self, job_name: str, audio_key: str, vocabulary: str | None = None) -> str: ...

    @abstractmethod
    def poll(self, job_name: str) -> Transcript | None:
        """The transcript if finished, None if still running. Raises on failure."""

    def wait(self, job_name: str, timeout: float = 180, interval: float = 2.0) -> Transcript:
        """Blocking helper for scripts only (web requests must stay short)."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            transcript = self.poll(job_name)
            if transcript is not None:
                return transcript
            time.sleep(interval)
        raise TranscriptionError(f"timed out after {timeout}s waiting for {job_name}")


class TranscribeASR(ASR):
    def __init__(self, settings: Settings | None = None, transcribe=None, s3=None):
        self._settings = settings or get_settings()
        region = self._settings.aws_region
        self._transcribe = transcribe or boto3.client("transcribe", region_name=region)
        self._s3 = s3 or boto3.client("s3", region_name=region)

    def start(self, job_name: str, audio_key: str, vocabulary: str | None = None) -> str:
        """Start a job. Output is written back to our bucket under transcripts/."""
        bucket = self._settings.s3_bucket
        kwargs = {
            "TranscriptionJobName": job_name,
            "Media": {"MediaFileUri": f"s3://{bucket}/{audio_key}"},
            "OutputBucketName": bucket,
            "OutputKey": f"transcripts/{job_name}.json",
            "IdentifyLanguage": True,
            "LanguageOptions": self._settings.transcribe_languages,
        }
        if vocabulary:
            kwargs["Settings"] = {"VocabularyName": vocabulary}
        self._transcribe.start_transcription_job(**kwargs)
        return job_name

    def poll(self, job_name: str) -> Transcript | None:
        """Check a job once. Returns the transcript if finished, None if still running.

        Never sleeps: web requests must stay short (API Gateway cuts off at ~29 s).
        """
        job = self._transcribe.get_transcription_job(TranscriptionJobName=job_name)[
            "TranscriptionJob"
        ]
        status = job["TranscriptionJobStatus"]
        if status == "FAILED":
            raise TranscriptionError(job.get("FailureReason", "unknown failure"))
        if status != "COMPLETED":
            return None
        body = self._s3.get_object(
            Bucket=self._settings.s3_bucket, Key=f"transcripts/{job_name}.json"
        )["Body"].read()
        transcript = parse_transcribe_output(json.loads(body))
        transcript.language = job.get("LanguageCode", transcript.language)
        return transcript


# Whisper names languages in English; the rest of the app uses language codes.
LANGUAGE_CODES = {
    "hindi": "hi-IN",
    "marathi": "mr-IN",
    "english": "en-IN",
    "tamil": "ta-IN",
    "telugu": "te-IN",
    "bengali": "bn-IN",
    "gujarati": "gu-IN",
    "kannada": "kn-IN",
    "malayalam": "ml-IN",
    "punjabi": "pa-IN",
    "urdu": "ur-IN",
    "odia": "or-IN",
}

# A short hint that nudges Whisper towards our vocabulary (it keeps English technical words
# like "spindle drive" instead of inventing Hindi spellings). Limited to ~224 tokens.
DEFAULT_PROMPT = (
    "फैक्ट्री की मशीन की मरम्मत के बारे में बातचीत। CNC, spindle drive, isolator, alarm, "
    "filter, hydraulic, bearing, coolant, fixture, setup."
)


class GroqASR(ASR):
    """Whisper on Groq. Transcribes inside start() (takes seconds) and saves the result to S3,
    so poll() works from any server and the interview code is identical for every provider."""

    URL = "https://api.groq.com/openai/v1/audio/transcriptions"

    def __init__(
        self,
        settings: Settings | None = None,
        storage: Storage | None = None,
        client: httpx.Client | None = None,
    ):
        self._settings = settings or get_settings()
        if not self._settings.groq_api_key:
            raise TranscriptionError("GROQ_API_KEY is empty; set it in .env")
        self._storage = storage or make_storage(self._settings)
        self._http = client or httpx.Client(timeout=120)

    @staticmethod
    def _key(job_name: str) -> str:
        return f"transcripts/{job_name}.json"

    def start(self, job_name: str, audio_key: str, vocabulary: str | None = None) -> str:
        try:
            audio = self._storage.get_bytes(audio_key)
            result = self._transcribe(audio, audio_key.rsplit("/", 1)[-1], vocabulary)
        except Exception as exc:  # noqa: BLE001  any failure becomes a clear "failed" session
            result = {"error": str(exc)[:300]}
        self._storage.put_bytes(
            self._key(job_name), json.dumps(result, ensure_ascii=False).encode(), "application/json"
        )
        return job_name

    def _transcribe(self, audio: bytes, filename: str, vocabulary: str | None) -> dict:
        response = self._http.post(
            self.URL,
            headers={"Authorization": f"Bearer {self._settings.groq_api_key}"},
            files={"file": (filename, audio)},
            data={
                "model": self._settings.groq_asr_model,
                "response_format": "verbose_json",
                # segments carry the "is this speech?" score used to drop invented text
                "timestamp_granularities[]": ["word", "segment"],
                "temperature": "0",
                "prompt": vocabulary or DEFAULT_PROMPT,
            },
        )
        if response.is_error:
            raise TranscriptionError(
                f"speech service error {response.status_code}: {response.text[:200]}"
            )
        return parse_groq_output(response.json())

    def poll(self, job_name: str) -> Transcript | None:
        raw = self._storage.get_bytes_or_none(self._key(job_name))
        if raw is None:
            return None
        data = json.loads(raw)
        if "error" in data:
            raise TranscriptionError(data["error"])
        return Transcript(
            text=data["text"],
            language=data["language"],
            words=[Word(w["text"], w["start"], w["end"]) for w in data["words"]],
        )


# Phrases Whisper invents from noise or silence (learned from subtitle data it was trained on).
PHANTOM_PHRASES = (
    "thank you for watching",
    "thanks for watching",
    "subtitles by",
    "amara.org",
    "please subscribe",
    "like and subscribe",
    "पर सब्सक्राइब",
    "देखने के लिए धन्यवाद",
)


def _probably_noise(segment: dict) -> bool:
    text = segment.get("text", "").lower()
    if any(p in text for p in PHANTOM_PHRASES):
        return True
    no_speech = segment.get("no_speech_prob", 0)
    return no_speech > 0.9 or (no_speech > 0.6 and segment.get("avg_logprob", 0) < -0.8)


def _speech_text(raw: dict) -> str:
    """Whisper invents sentences ("Thank you for watching") when it hears only noise. Each segment
    carries its own estimate that it is not speech, so drop the segments it is unsure about."""
    segments = raw.get("segments")
    if not segments:
        text = (raw.get("text") or "").strip()
        return "" if _probably_noise({"text": text}) else text
    kept = [s["text"].strip() for s in segments if not _probably_noise(s)]
    return " ".join(t for t in kept if t)


def parse_groq_output(raw: dict) -> dict:
    """Normalise Whisper's reply to {text, language (code), words:[{text,start,end}]}."""
    name = str(raw.get("language", "")).lower()
    return {
        "text": _speech_text(raw),
        "language": LANGUAGE_CODES.get(name, name or "hi-IN"),
        "words": [
            {"text": w["word"].strip(), "start": float(w["start"]), "end": float(w["end"])}
            for w in raw.get("words", [])
        ],
    }


def make_asr(settings: Settings | None = None) -> ASR:
    s = settings or get_settings()
    return TranscribeASR(s) if s.asr_provider == "transcribe" else GroqASR(s)
