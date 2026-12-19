"""Voice guide and voice search, with a fake voice and fake speech-to-text."""

import pytest

from app.deps import get_tts
from app.main import app
from tests.conftest import as_user


class FakeTTS:
    voice = "test"

    def __init__(self):
        self.said: list[str] = []

    def speak(self, text: str) -> bytes:
        self.said.append(text)
        return b"mp3"


@pytest.fixture
def tts(client):
    fake = FakeTTS()
    app.dependency_overrides[get_tts] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_tts, None)


def test_guide_reads_only_card_text_and_generates_each_clip_once(client, tts):
    sagar = as_user("sagar")
    card = client.get("/machines/CNC-03/cards", headers=sagar).json()[0]
    url = f"/cards/{card['id']}/speech"
    first = client.get(url, headers=sagar, params={"part": "step", "number": 1})
    assert first.status_code == 200
    assert card["body"]["steps"][0]["text"].rstrip("।.") in first.json()["text"]
    client.get(url, headers=sagar, params={"part": "step", "number": 1})
    assert len(tts.said) == 1  # the second request came from the cache
    assert client.get(url, headers=sagar, params={"part": "step", "number": 99}).status_code == 404


def test_voice_search_rejects_non_audio(client):
    r = client.post(
        "/transcribe", headers={**as_user("sagar"), "Content-Type": "text/plain"}, content=b"x"
    )
    assert r.status_code == 415


def test_the_question_can_be_heard_only_by_the_person_being_interviewed(client, tts):
    ramesh = as_user("ramesh")
    sid = client.post(
        "/sessions", headers=ramesh, json={"machine_id": "CNC-03", "card_type": "fix"}
    ).json()["id"]
    url = f"/sessions/{sid}/speech"
    assert client.get(url, headers=ramesh).status_code == 404  # nothing asked yet
    assert client.get(url, headers=as_user("sagar")).status_code == 404
