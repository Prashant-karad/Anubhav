"""The AI pipeline: interview turn -> card -> verification. Pure logic over BedrockLLM."""

import json

from app.checklists import items_for
from app.config import Settings, get_settings
from app.prompts import render
from app.questions import LANGUAGE_NAMES, acceptable, fallback
from app.schemas import (
    Card,
    CardType,
    Coverage,
    InterviewTurn,
    QuestionText,
    RankResult,
    VerifyResult,
)
from app.services.asr import Transcript
from app.services.llm import LLM, make_llm

_LISTS = ("symptoms", "tools", "ppe", "parts")
_TEXTS = ("skill", "if_not_fixed")
_STEP_FIELDS = ("warning", "tool", "minutes")


def _details(card: Card) -> dict[str, str]:
    """Every optional claim in the card, keyed by an id the checker can point back to."""
    out: dict[str, str] = {}
    for name in _LISTS:
        for i, value in enumerate(getattr(card, name)):
            out[f"{name}.{i}"] = value if isinstance(value, str) else f"{value.name} x{value.qty}"
    for name in _TEXTS:
        if getattr(card, name):
            out[name] = getattr(card, name)
    if card.time_minutes is not None:
        out["time_minutes"] = f"{card.time_minutes} minutes"
    for i, step in enumerate(card.steps):
        for name in _STEP_FIELDS:
            if getattr(step, name):
                out[f"step.{i}.{name}"] = f"{getattr(step, name)} (step: {step.text_en})"
    return out


def _remove_details(card: Card, rejected: set[str]) -> None:
    # Step ids refer to positions before any step is dropped, so this runs first.
    for i, step in enumerate(card.steps):
        for name in _STEP_FIELDS:
            if f"step.{i}.{name}" in rejected:
                setattr(step, name, None if name == "minutes" else "")
    for name in _LISTS:
        kept = [v for i, v in enumerate(getattr(card, name)) if f"{name}.{i}" not in rejected]
        setattr(card, name, kept)
    for name in _TEXTS:
        if name in rejected:
            setattr(card, name, "")
    if "time_minutes" in rejected:
        card.time_minutes = None


def _clear_unspoken_part_numbers(card: Card, transcript_text: str) -> None:
    """A wrong part number sends someone to the wrong spare, so it must have been spoken."""

    def plain(value: str) -> str:
        return "".join(ch for ch in value.lower() if ch.isalnum())

    spoken = plain(transcript_text)
    for part in card.parts:
        if part.part_number and plain(part.part_number) not in spoken:
            part.part_number = ""


class Pipeline:
    def __init__(self, llm: LLM | None = None, settings: Settings | None = None):
        self._settings = settings or get_settings()
        self._llm = llm or make_llm(self._settings)

    def next_turn(
        self,
        card_type: CardType,
        machine: str,
        context: str,
        language: str,
        conversation: list[str],
        asked_items: list[str],
    ) -> InterviewTurn:
        """Decide whether the card is complete or what single question to ask next.

        The AI judges what is already covered and phrases the question. Plain code chooses
        which checklist item to ask about, so each item is asked at most once and the loop
        always ends.
        """
        checklist = items_for(card_type)
        if len(asked_items) >= self._settings.max_interview_questions:
            return InterviewTurn(complete=True)

        said = "\n---\n".join(conversation)
        items_text = "\n".join(f"- {key}: {meaning}" for key, meaning in checklist)
        spoken = LANGUAGE_NAMES.get(language, LANGUAGE_NAMES["hi-IN"])
        seen = self._llm.structured(
            self._settings.model_fast,
            render(
                "coverage",
                card_type=card_type.value,
                machine=machine,
                items=items_text,
                language=spoken,
            ),
            f"What the expert has said so far:\n{said}",
            Coverage,
        )
        summary = {"problem": seen.problem.strip(), "fix": seen.fix.strip()}
        missing = [key for key, _ in checklist if not seen.covered.get(key, False)]
        pending = [key for key in missing if key not in asked_items]
        if not pending:
            return InterviewTurn(complete=True, missing=missing, **summary)

        item = pending[0]
        meaning = dict(checklist)[item]
        question = self._llm.structured(
            self._settings.model_smart,
            render("question", machine=machine, language=spoken, item=f"{item}: {meaning}"),
            f"What the expert has said so far:\n{said}",
            QuestionText,
        ).question.strip()
        if not acceptable(question, language):
            question = fallback(item, language)  # never show the worker a garbled question
        return InterviewTurn(
            complete=False, missing=missing, next_question=question, item=item, **summary
        )

    def build_card(
        self, card_type: CardType, machine: str, language: str, transcript: Transcript | str
    ) -> Card:
        """Write the card, then drop any step the verifier says the transcript does not support."""
        text = transcript.text if isinstance(transcript, Transcript) else transcript
        system = render("card", card_type=card_type.value, machine=machine, language=language)
        card = self._llm.structured(self._settings.model_smart, system, text, Card)
        card = self._drop_unsupported(card, text)
        _clear_unspoken_part_numbers(card, text)
        if isinstance(transcript, Transcript):
            for step in card.steps:
                step.audio_start = transcript.time_of(step.quote)
        return card

    def _drop_unsupported(self, card: Card, transcript_text: str) -> Card:
        """Ask a second model to check every claim; remove what the expert did not say."""
        details = _details(card)
        if not card.steps and not details:
            return card
        steps_json = json.dumps(
            [
                {"index": i, "text_en": s.text_en, "quote": s.quote}
                for i, s in enumerate(card.steps)
            ],
            ensure_ascii=False,
        )
        user = (
            f"TRANSCRIPT:\n{transcript_text}\n\nSTEPS:\n{steps_json}"
            f"\n\nDETAILS:\n{json.dumps(details, ensure_ascii=False)}"
        )
        result = self._llm.structured(
            self._settings.model_fast, render("verify"), user, VerifyResult
        )
        _remove_details(card, set(result.unsupported_details))
        rejected = {v.step_index for v in result.verdicts if not v.supported}
        card.steps = [s for i, s in enumerate(card.steps) if i not in rejected]
        return card

    def rank(self, query: str, candidates: list[dict]) -> list[str]:
        """Order candidate cards by relevance to a worker's query (any language, mixed allowed).

        Returns card ids only. The model's answer is checked against the ids we sent, so it
        can never point the worker at a card that was not a candidate.
        """
        if not candidates:
            return []
        listing = json.dumps(candidates, ensure_ascii=False)
        user = f"QUERY: {query}\n\nCARDS:\n{listing}"
        result = self._llm.structured(self._settings.model_fast, render("search"), user, RankResult)
        known = {c["card_id"] for c in candidates}
        seen: set[str] = set()
        ordered = []
        for item in result.ranked:
            if item.card_id in known and item.card_id not in seen:
                seen.add(item.card_id)
                ordered.append(item.card_id)
        return ordered
