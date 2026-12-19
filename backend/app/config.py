"""Application settings, read from environment variables or the repo-root .env file."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", extra="ignore")

    aws_region: str = "ap-south-1"
    s3_bucket: str = ""
    # Where voice clips and photos are kept: "s3" (AWS) or "local" (a folder on this computer).
    storage_backend: Literal["s3", "local"] = "s3"
    local_storage_dir: str = str(ROOT_DIR / "backend" / ".local_storage")
    bedrock_model_fast: str = ""
    bedrock_model_smart: str = ""

    # Which services do the AI and the speech-to-text. Switching is one line in .env.
    llm_provider: Literal["gemini", "groq", "bedrock"] = "gemini"
    asr_provider: Literal["groq", "transcribe"] = "groq"
    gemini_api_key: str = ""
    groq_api_key: str = ""
    llm_model_fast: str = ""  # model for quick steps: interview questions, checking, search
    llm_model_smart: str = ""  # model for writing the card
    groq_asr_model: str = "whisper-large-v3"
    database_url: str = "postgresql://anubhav:anubhav@localhost:5432/anubhav"
    sarvam_api_key: str = ""
    # Voice guide: who reads cards aloud. Empty voice = the provider's default.
    tts_provider: Literal["sarvam", "polly"] = "sarvam"
    tts_voice: str = ""
    # Picture generation (scripts/make_image.py). Uses GEMINI_API_KEY.
    gemini_image_model: str = "gemini-3.1-flash-image"
    # Browser origins allowed to call the API. Add the deployed site address here (comma list).
    # Demo helpers: lets the record screen play ready-made sample voices (no microphone needed).
    demo_mode: bool = False
    cors_origins: str = "http://localhost:5173"

    @property
    def model_fast(self) -> str:
        return self.bedrock_model_fast if self.llm_provider == "bedrock" else self.llm_model_fast

    @property
    def model_smart(self) -> str:
        return self.bedrock_model_smart if self.llm_provider == "bedrock" else self.llm_model_smart

    # Languages Transcribe may auto-detect. Extend as we verify more.
    transcribe_languages: list[str] = ["hi-IN", "en-IN", "mr-IN"]

    # Interview guard rails: the AI decides when the card is complete, this is only a safety cap.
    max_interview_questions: int = 10


@lru_cache
def get_settings() -> Settings:
    return Settings()
