import json

from app.checklists import items_for
from app.config import Settings
from app.schemas import CardType
from app.services.asr import Transcript, Word
from app.services.llm import BedrockLLM
from app.services.pipeline import Pipeline
from tests.test_llm import FakeBedrock

FIX_ITEMS = [key for key, _ in items_for(CardType.FIX)]
SETTINGS = Settings(llm_model_fast="fast", llm_model_smart="smart", max_interview_questions=2)

CARD = {
    "type": "fix",
    "title": "फिल्टर साफ करें",
    "title_en": "Clean the filter",
    "language": "hi-IN",
    "safety": ["मेन आइसोलेटर बंद करें"],
    "steps": [
        {"text": "फिल्टर साफ करें", "text_en": "Clean the filter", "quote": "फिल्टर साफ किया"},
        {"text": "ड्राइव बदलें", "text_en": "Replace the drive", "quote": "ड्राइव बदली"},
    ],
}


def make_pipeline(replies, cap=None):
    settings = (
        SETTINGS if cap is None else SETTINGS.model_copy(update={"max_interview_questions": cap})
    )
    return Pipeline(llm=BedrockLLM(client=FakeBedrock(replies)), settings=settings)


def coverage(**flags) -> str:
    return json.dumps({"covered": {k: flags.get(k, False) for k in FIX_ITEMS}})


def question(text: str) -> str:
    return json.dumps({"question": text})


def test_interview_stops_at_cap_without_calling_model():
    pipeline = make_pipeline([])
    turn = pipeline.next_turn(CardType.FIX, "CNC-03", "", "hi-IN", ["a"], asked_items=["x", "y"])
    assert turn.complete


def test_interview_asks_the_first_missing_item_in_priority_order():
    covered = coverage(problem=True, fix_done=True, safety=True)
    pipeline = make_pipeline([covered, question("आपको कैसे पता चला?")])
    turn = pipeline.next_turn(CardType.FIX, "CNC-03", "", "hi-IN", ["Expert: a"], asked_items=[])
    assert not turn.complete and turn.item == "how_known" and turn.next_question
    assert "how_known" in turn.missing and "safety" not in turn.missing


def test_an_item_is_never_asked_twice_and_interview_ends_when_all_were_asked():
    # nothing covered, but the first four were already asked: next is "cause"
    pipeline = make_pipeline([coverage(), question("इसका कारण क्या था?")], cap=10)
    turn = pipeline.next_turn(
        CardType.FIX,
        "CNC-03",
        "",
        "hi-IN",
        ["Expert: a"],
        asked_items=["problem", "fix_done", "safety", "how_known"],
    )
    assert turn.item == "cause"
    # every uncovered item has been asked already: done, even though the AI says "missing"
    every = FIX_ITEMS
    done = (
        make_pipeline([coverage()], cap=10)
        .next_turn(CardType.FIX, "CNC-03", "", "hi-IN", ["Expert: a"], asked_items=every)
        .complete
    )
    assert done is True


def test_interview_is_complete_when_everything_is_covered():
    all_true = dict.fromkeys(FIX_ITEMS, True)
    turn = make_pipeline([coverage(**all_true)]).next_turn(
        CardType.FIX, "CNC-03", "", "hi-IN", ["Expert: a"], asked_items=[]
    )
    assert turn.complete and turn.missing == []


def test_unsupported_steps_are_dropped_and_audio_time_attached():
    verdicts = {
        "verdicts": [
            {"step_index": 0, "supported": True},
            {"step_index": 1, "supported": False, "note": "not in transcript"},
        ]
    }
    transcript = Transcript(
        text="फिल्टर साफ किया", language="hi-IN", words=[Word("फिल्टर", 4.2, 4.6)]
    )
    card = make_pipeline([json.dumps(CARD), json.dumps(verdicts)]).build_card(
        CardType.FIX, "CNC-03", "hi-IN", transcript
    )
    assert [s.text_en for s in card.steps] == ["Clean the filter"]
    assert card.steps[0].audio_start == 4.2


def test_rank_ignores_ids_the_model_made_up_and_duplicates():
    reply = json.dumps(
        {"ranked": [{"card_id": "ghost"}, {"card_id": "b"}, {"card_id": "a"}, {"card_id": "b"}]}
    )
    candidates = [{"card_id": "a", "title": "x"}, {"card_id": "b", "title": "y"}]
    assert make_pipeline([reply]).rank("query", candidates) == ["b", "a"]
    assert make_pipeline([]).rank("query", []) == []  # nothing to rank: no model call
