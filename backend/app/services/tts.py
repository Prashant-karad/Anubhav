"""Text to speech for the voice guide: Sarvam (bulbul:v3) or Amazon Polly, chosen in .env."""

import base64
from abc import ABC, abstractmethod

import boto3
import httpx

from app.config import Settings, get_settings


class SpeechError(RuntimeError):
    pass


class TTS(ABC):
    voice: str

    @abstractmethod
    def speak(self, text: str) -> bytes:
        """MP3 bytes of `text` read in Hindi (English words inside it are fine)."""


class SarvamTTS(TTS):
    URL = "https://api.sarvam.ai/text-to-speech"

    def __init__(self, settings: Settings, client: httpx.Client | None = None):
        if not settings.sarvam_api_key:
            raise SpeechError("SARVAM_API_KEY is empty; set it in .env")
        self._key = settings.sarvam_api_key
        self.voice = settings.tts_voice or "shubh"
        self._http = client or httpx.Client(timeout=60)

    def speak(self, text: str) -> bytes:
        response = self._http.post(
            self.URL,
            headers={"api-subscription-key": self._key},
            json={
                "text": text[:2500],
                "language_code": "hi-IN",
                "model": "bulbul:v3",
                "speaker": self.voice,
                "pace": 1.0,
                "temperature": 0.75,  # a bit livelier than the default, less "announcement"
                "output_audio_codec": "mp3",
                "enable_preprocessing": True,
            },
        )
        if response.is_error:
            raise SpeechError(f"voice service error {response.status_code}")
        return base64.b64decode(response.json()["audios"][0])


class PollyTTS(TTS):
    def __init__(self, settings: Settings, client=None):
        self.voice = settings.tts_voice or "Kajal"
        self._client = client or boto3.client("polly", region_name=settings.aws_region)

    def speak(self, text: str) -> bytes:
        try:
            result = self._client.synthesize_speech(
                Text=text[:2900],
                VoiceId=self.voice,
                Engine="neural",
                LanguageCode="hi-IN",
                OutputFormat="mp3",
            )
        except Exception as exc:  # noqa: BLE001  boto raises many types
            raise SpeechError(f"Polly failed: {type(exc).__name__}") from exc
        return result["AudioStream"].read()


def make_tts(settings: Settings | None = None) -> TTS:
    s = settings or get_settings()
    return PollyTTS(s) if s.tts_provider == "polly" else SarvamTTS(s)
