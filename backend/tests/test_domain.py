import pytest

from app.domain import Approver, PermissionDenied, RuleViolation, check_can_approve, risk_level
from app.schemas import Card, CardType, Step

STEP = Step(text="a", text_en="a", quote="a")


def card(safety=("isolate",), steps=(STEP,)) -> Card:
    return Card(
        type=CardType.FIX,
        title="t",
        title_en="t",
        language="hi-IN",
        safety=list(safety),
        steps=list(steps),
    )


def approve(**overrides):
    args = dict(
        status="draft",
        expert_id="ramesh",
        approver=Approver("anil", "supervisor"),
        card=card(),
        no_hazard_confirmed=False,
    )
    args.update(overrides)
    check_can_approve(**args)


def test_valid_approval_passes():
    approve()


def test_only_supervisors_approve():
    with pytest.raises(PermissionDenied):
        approve(approver=Approver("sagar", "technician"))


def test_expert_cannot_approve_own_card():
    with pytest.raises(PermissionDenied):
        approve(approver=Approver("ramesh", "supervisor"))


def test_safety_gate():
    with pytest.raises(RuleViolation):
        approve(card=card(safety=()))
    approve(card=card(safety=()), no_hazard_confirmed=True)  # explicit confirmation is allowed


def test_empty_card_and_double_approval_rejected():
    with pytest.raises(RuleViolation):
        approve(card=card(steps=()))
    with pytest.raises(RuleViolation):
        approve(status="verified")


@pytest.mark.parametrize(
    ("count", "experts", "leaving", "expected"),
    [
        (0, [], set(), "gap"),
        (2, ["a"], {"a"}, "red"),
        (2, ["a"], set(), "amber"),
        (3, ["a", "b"], {"a"}, "green"),
    ],
)
def test_risk_level(count, experts, leaving, expected):
    assert risk_level(card_count=count, expert_ids=experts, leaving_expert_ids=leaving) == expected
