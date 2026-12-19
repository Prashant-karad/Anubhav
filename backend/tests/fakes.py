"""Stand-ins for AWS-backed services, injected through FastAPI dependencies."""

from app.schemas import Card, CardType, InterviewTurn, Step
from app.services.asr import Transcript, TranscriptionError


class FakeStorage:
    def presign_upload(self, key: str, content_type: str, expires: int = 900) -> str:
        return f"https://fake-s3.example/{key}?type={content_type}"

    def presign_download(self, key: str, expires: int = 3600) -> str:
        return f"https://fake-s3.example/{key}?signed"

    def __init__(self):
        self.files: dict[str, bytes] = {}

    def put_bytes(self, key: str, data: bytes, content_type: str = "") -> None:
        self.files[key] = data

    def get_bytes_or_none(self, key: str) -> bytes | None:
        return self.files.get(key)


class FakeASR:
    """Jobs stay 'running' until the test calls finish_job()."""

    def __init__(self):
        self.started: dict[str, str] = {}
        self.results: dict[str, Transcript | Exception] = {}

    def start(self, job_name: str, audio_key: str, vocabulary=None) -> str:
        self.started[job_name] = audio_key
        return job_name

    def finish_job(self, job_name: str, text: str, language: str = "hi-IN") -> None:
        self.results[job_name] = Transcript(text=text, language=language)

    def fail_job(self, job_name: str) -> None:
        self.results[job_name] = TranscriptionError("bad audio")

    def poll(self, job_name: str):
        result = self.results.get(job_name)
        if isinstance(result, Exception):
            raise result
        return result


class FakePipeline:
    def __init__(self):
        self.turns: list[InterviewTurn] = []
        self.rank_result: list[str] = []
        self.rank_candidates: list[dict] = []
        self.built_from: str = ""

    def next_turn(self, card_type, machine, context, language, conversation, asked_items):
        if self.turns:
            return self.turns.pop(0)
        return InterviewTurn(complete=True)

    def build_card(self, card_type, machine, language, transcript) -> Card:
        self.built_from = transcript if isinstance(transcript, str) else transcript.text
        return Card(
            type=CardType(card_type),
            title="शीर्षक",
            title_en="Title",
            language="xx",
            safety=["isolate"],
            steps=[Step(text="a", text_en="a", quote="a")],
        )

    def rank(self, query: str, candidates: list[dict]) -> list[str]:
        self.rank_candidates = candidates
        return self.rank_result
