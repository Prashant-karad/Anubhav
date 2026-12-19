"""Data shapes shared by the API and the AI pipeline.

The LLM must return JSON that validates against these models, so a malformed or
incomplete answer is caught in code instead of reaching a worker.
"""

from enum import StrEnum

from pydantic import BaseModel, Field


class CardType(StrEnum):
    FIX = "fix"
    SETUP = "setup"
    TUNING = "tuning"


class CardStatus(StrEnum):
    DRAFT = "draft"  # grey, "Not checked yet"
    VERIFIED = "verified"  # green, approved by a supervisor


class Step(BaseModel):
    """One action in a card, always traceable to what the expert said."""

    text: str = Field(description="The action, in the expert's language")
    text_en: str = Field(description="The same action in English")
    key_point: str = Field(default="", description="What makes this step go right")
    reason: str = Field(default="", description="Why this step is done")
    warning: str = Field(default="", description="A caution the expert gave for this step")
    tool: str = Field(
        default="", description="Tool or item used in this step, if the expert named one"
    )
    minutes: int | None = Field(default=None, description="How long it takes, if the expert said")
    quote: str = Field(description="Exact words from the transcript that support this step")
    audio_start: float | None = Field(default=None, description="Seconds into the recording")


class Setting(BaseModel):
    name: str
    from_value: str = ""
    to_value: str = ""
    undo_when: str = ""


class Part(BaseModel):
    name: str
    part_number: str = ""
    qty: str = "1"


class Card(BaseModel):
    type: CardType
    title: str
    title_en: str
    language: str = Field(description="Language code of the expert, e.g. hi-IN")
    problem: str = Field(
        default="", description="Symptom (fix), problem seen (tuning) or job (setup)"
    )
    cause: str = ""
    safety: list[str] = Field(default_factory=list, description="Safety steps, shown first")
    no_hazard_note: str = Field(
        default="", description="Set only if the expert said no hazard applies"
    )
    steps: list[Step]
    checks: list[str] = Field(default_factory=list, description="How to confirm it worked")
    settings: list[Setting] = Field(default_factory=list, description="Tuning/setup values")
    part_number: str = ""
    symptoms: list[str] = Field(default_factory=list, description="How the problem shows itself")
    tools: list[str] = Field(default_factory=list, description="Tools and items to keep ready")
    parts: list[Part] = Field(default_factory=list, description="Spare parts, if any")
    ppe: list[str] = Field(default_factory=list, description="Protective gear to wear")
    time_minutes: int | None = Field(default=None, description="Total time, if the expert said")
    skill: str = Field(default="", description="Who can do it: beginner, experienced, expert")
    if_not_fixed: str = Field(default="", description="What to do if the steps do not work")


class InterviewTurn(BaseModel):
    """The interviewer's decision after reading everything the expert said so far."""

    complete: bool = Field(description="True when the card has everything it needs")
    missing: list[str] = Field(default_factory=list, description="Checklist items still missing")
    next_question: str = Field(
        default="", description="One short question, in the expert's language"
    )
    item: str = Field(default="", description="Checklist item this question is about")
    problem: str = ""
    fix: str = ""


class StepVerdict(BaseModel):
    step_index: int
    supported: bool
    note: str = ""


class VerifyResult(BaseModel):
    verdicts: list[StepVerdict]
    unsupported_details: list[str] = Field(
        default_factory=list, description="Ids of extra details the transcript does not support"
    )


class RankedCard(BaseModel):
    card_id: str
    reason: str = ""


class RankResult(BaseModel):
    ranked: list[RankedCard]


class Coverage(BaseModel):
    covered: dict[str, bool]
    problem: str = ""  # one short line, shown back to the expert while they answer
    fix: str = ""


class QuestionText(BaseModel):
    question: str
