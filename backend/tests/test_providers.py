import json

import httpx
import pytest

from app.config import Settings
from app.schemas import InterviewTurn
from app.services.asr import GroqASR, TranscriptionError, parse_groq_output
from app.services.llm import ChatCompletionsLLM, LLMError


def chat_client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def reply(text: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})


def test_chat_client_sends_system_and_messages_and_parses_reply():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return reply('{"complete": true}')

    llm = ChatCompletionsLLM("https://x.test/v1", "KEY", client=chat_client(handler))
    turn = llm.structured("m1", "be strict", "hello", InterviewTurn)
    assert turn.complete is True
    assert seen["auth"] == "Bearer KEY"
    assert seen["body"]["model"] == "m1"
    assert seen["body"]["messages"][0] == {"role": "system", "content": "be strict"}
    assert seen["body"]["messages"][1] == {"role": "user", "content": "hello"}


def test_chat_client_retries_on_rate_limit(monkeypatch):
    monkeypatch.setattr("app.services.llm.time.sleep", lambda _: None)
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(429, headers={"retry-after": "1"}) if len(calls) == 1 else reply("ok")

    llm = ChatCompletionsLLM("https://x.test", "KEY", client=chat_client(handler))
    assert llm.text("m", "s", [{"role": "user", "content": [{"text": "hi"}]}]) == "ok"
    assert len(calls) == 2


def test_chat_client_error_never_leaks_the_key():
    def handler(request):
        return httpx.Response(401, text="bad key")

    llm = ChatCompletionsLLM("https://x.test", "SECRET-KEY", client=chat_client(handler))
    with pytest.raises(LLMError) as err:
        llm.text("m", "s", [{"role": "user", "content": [{"text": "hi"}]}])
    assert "SECRET-KEY" not in str(err.value) and "401" in str(err.value)


def test_missing_key_and_model_are_clear_errors():
    with pytest.raises(LLMError, match="API key"):
        ChatCompletionsLLM("https://x.test", "")
    llm = ChatCompletionsLLM("https://x.test", "K", client=chat_client(lambda r: reply("x")))
    with pytest.raises(LLMError, match="LLM_MODEL"):
        llm.text("", "s", [])


class MemoryStorage:
    def __init__(self, files=None):
        self.files = files or {}

    def get_bytes(self, key):
        return self.files[key]

    def get_bytes_or_none(self, key):
        return self.files.get(key)

    def put_bytes(self, key, data, content_type):
        self.files[key] = data


WHISPER = {
    "language": "hindi",
    "text": " फिल्टर साफ किया ",
    "words": [
        {"word": " फिल्टर", "start": 1.5, "end": 1.9},
        {"word": "साफ", "start": 2.0, "end": 2.2},
    ],
}


def make_groq(handler, files=None):
    return GroqASR(
        Settings(groq_api_key="K"), storage=MemoryStorage(files), client=chat_client(handler)
    )


def test_parse_groq_output_normalises_language_and_words():
    out = parse_groq_output(WHISPER)
    assert out["language"] == "hi-IN" and out["text"] == "फिल्टर साफ किया"
    assert out["words"][0] == {"text": "फिल्टर", "start": 1.5, "end": 1.9}


def test_groq_asr_start_then_poll_round_trip_through_storage():
    asr = make_groq(lambda r: httpx.Response(200, json=WHISPER), {"audio/s/a.webm": b"bytes"})
    assert asr.poll("job1") is None  # nothing saved yet
    asr.start("job1", "audio/s/a.webm")
    t = asr.poll("job1")
    assert t.text == "फिल्टर साफ किया" and t.language == "hi-IN"
    assert t.time_of("साफ") == 2.0


def test_groq_failure_becomes_a_failed_job_not_a_crash():
    asr = make_groq(lambda r: httpx.Response(500, text="boom"), {"audio/s/a.webm": b"x"})
    asr.start("job2", "audio/s/a.webm")
    with pytest.raises(TranscriptionError, match="500"):
        asr.poll("job2")
    # a missing audio file is also reported, not raised from start()
    asr.start("job3", "audio/s/missing.webm")
    with pytest.raises(TranscriptionError):
        asr.poll("job3")


def test_groq_needs_a_key():
    with pytest.raises(TranscriptionError, match="GROQ_API_KEY"):
        GroqASR(Settings(groq_api_key=""), storage=MemoryStorage())


def test_whisper_made_up_text_over_noise_is_dropped():
    raw = {
        "text": "Thank you for watching! फिल्टर साफ किया",
        "language": "hindi",
        "segments": [
            {"text": "Thank you for watching!", "no_speech_prob": 0.93, "avg_logprob": -0.5},
            {"text": "फिल्टर साफ किया", "no_speech_prob": 0.02, "avg_logprob": -0.2},
        ],
    }
    assert parse_groq_output(raw)["text"] == "फिल्टर साफ किया"
    noise_only = {**raw, "segments": raw["segments"][:1]}
    assert parse_groq_output(noise_only)["text"] == ""


def test_well_known_whisper_phantom_phrases_are_dropped_even_when_it_sounds_sure():
    raw = {
        "text": " Subtitles by the Amara.org community",
        "language": "english",
        "segments": [
            {
                "text": " Subtitles by the Amara.org community",
                "no_speech_prob": 0,
                "avg_logprob": -0.2,
            }
        ],
    }
    assert parse_groq_output(raw)["text"] == ""


def test_local_storage_round_trip_and_signed_links(tmp_path):
    import time

    from app.config import Settings
    from app.services.storage import LocalStorage

    store = LocalStorage(Settings(local_storage_dir=str(tmp_path), _env_file=None))
    store.put_bytes("audio/s1/a.webm", b"voice")
    assert store.get_bytes("audio/s1/a.webm") == b"voice"
    assert store.get_bytes_or_none("audio/s1/missing.webm") is None
    # a key that tries to escape the folder is refused
    import pytest

    with pytest.raises(ValueError):
        store.put_bytes("../escape.txt", b"x")
    exp = int(time.time()) + 60
    good = store._sign("GET", "audio/s1/a.webm", exp)
    assert store.verify("GET", "audio/s1/a.webm", exp, good)
    assert not store.verify("PUT", "audio/s1/a.webm", exp, good)  # signature is per method
    assert not store.verify(
        "GET", "audio/s1/a.webm", exp - 120, store._sign("GET", "audio/s1/a.webm", exp - 120)
    )
