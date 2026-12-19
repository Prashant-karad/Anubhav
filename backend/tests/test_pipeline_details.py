"""Optional card details must be traceable to the expert, the same as steps."""

from app.schemas import Card, CardType, Part, Step, StepVerdict, VerifyResult
from app.services.pipeline import Pipeline


class ScriptedLLM:
    def __init__(self, card: Card, verdict: VerifyResult):
        self.card, self.verdict = card, verdict

    def structured(self, model, system, user, schema):
        return self.card if schema is Card else self.verdict


def test_invented_details_and_part_numbers_are_removed():
    card = Card(
        type=CardType.FIX,
        title="t",
        title_en="t",
        language="hi-IN",
        steps=[Step(text="a", text_en="a", quote="filter saaf kiya", warning="made up", minutes=5)],
        tools=["Air gun", "Invented tool"],
        parts=[Part(name="Filter", part_number="FLT-999")],
        time_minutes=30,
    )
    verdict = VerifyResult(
        verdicts=[StepVerdict(step_index=0, supported=True)],
        unsupported_details=["tools.1", "step.0.warning", "time_minutes"],
    )
    built = Pipeline(ScriptedLLM(card, verdict)).build_card(
        CardType.FIX, "CNC-03", "hi-IN", "air gun se filter saaf kiya"
    )
    assert built.tools == ["Air gun"]
    assert built.steps[0].warning == "" and built.steps[0].minutes == 5
    assert built.time_minutes is None
    assert built.parts[0].part_number == ""
