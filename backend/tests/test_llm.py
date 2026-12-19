import pytest

from app.schemas import InterviewTurn
from app.services.llm import BedrockLLM, LLMError, extract_json


class FakeBedrock:
    """Returns queued replies in Converse response format."""

    def __init__(self, replies: list[str]):
        self.replies = list(replies)
        self.calls = 0

    def converse(self, **kwargs):
        self.calls += 1
        return {"output": {"message": {"content": [{"text": self.replies.pop(0)}]}}}


def test_extract_json_plain():
    assert extract_json('{"a": 1}') == {"a": 1}


def test_extract_json_fenced_with_prose():
    assert extract_json('Here you go:\n```json\n{"a": 2}\n```') == {"a": 2}


def test_extract_json_missing():
    with pytest.raises(LLMError):
        extract_json("no json here")


def test_structured_ok():
    llm = BedrockLLM(client=FakeBedrock(['{"complete": false, "next_question": "क्यों?"}']))
    turn = llm.structured("m", "sys", "hi", InterviewTurn)
    assert turn.complete is False and turn.next_question == "क्यों?"


def test_structured_retries_once_then_succeeds():
    fake = FakeBedrock(["not json", '{"complete": true}'])
    turn = BedrockLLM(client=fake).structured("m", "sys", "hi", InterviewTurn)
    assert turn.complete is True and fake.calls == 2


def test_structured_gives_up_after_retry():
    fake = FakeBedrock(["bad", "still bad"])
    with pytest.raises(LLMError):
        BedrockLLM(client=fake).structured("m", "sys", "hi", InterviewTurn)


def test_empty_model_id_is_a_clear_error():
    with pytest.raises(LLMError, match="BEDROCK_MODEL"):
        BedrockLLM(client=FakeBedrock([])).text("", "sys", [])
