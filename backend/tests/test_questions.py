"""The worker must never see a garbled or wrong-language question."""

import pytest

from app.checklists import CHECKLISTS
from app.questions import FALLBACK, acceptable, fallback
from app.session_flow import interview_language


@pytest.mark.parametrize("heard", ["latin", "en-IN", "", "la"])
def test_a_wrong_language_guess_does_not_change_the_interview(heard):
    assert interview_language("hi-IN", heard) == "hi-IN"


def test_another_indian_language_is_followed():
    assert interview_language("hi-IN", "mr-IN") == "mr-IN"


def test_latin_text_is_rejected_for_a_hindi_interview():
    assert not acceptable("Quid fecisti ut machinam tutam facias?", "hi-IN")
    assert acceptable("Cover खोलने से पहले main switch बंद किया था?", "hi-IN")


def test_every_checklist_item_has_a_fallback_question_that_passes_the_check():
    for items in CHECKLISTS.values():
        for key, _ in items:
            assert key in FALLBACK
            assert acceptable(fallback(key, "hi-IN"), "hi-IN"), key
            assert acceptable(fallback(key, "en-IN"), "en-IN"), key
