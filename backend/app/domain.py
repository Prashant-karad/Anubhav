"""Business rules, kept free of web and database code so they are easy to test and reason about."""

from dataclasses import dataclass

from app.schemas import Card


class PermissionDenied(Exception):
    """The user is not allowed to do this (HTTP 403)."""


class RuleViolation(Exception):
    """The action is allowed in general but breaks a business rule (HTTP 422)."""


@dataclass(frozen=True)
class Approver:
    id: str
    role: str


def check_can_approve(
    *, status: str, expert_id: str, approver: Approver, card: Card, no_hazard_confirmed: bool
) -> None:
    """Rules for turning a draft card green.

    1. Only supervisors verify (least privilege).
    2. The expert cannot verify their own card (separation of duties, "four-eyes").
    3. A card needs safety steps, or the supervisor must confirm that no hazard applies.
       Unchecked text next to a running machine is the main risk of this product.
    4. A card needs at least one step.
    """
    if approver.role != "supervisor":
        raise PermissionDenied("only a supervisor can verify a card")
    if approver.id == expert_id:
        raise PermissionDenied("a card must be verified by someone other than the expert")
    if status == "verified":
        raise RuleViolation("this card is already verified")
    if not card.steps:
        raise RuleViolation("a card needs at least one step")
    if not card.safety and not no_hazard_confirmed:
        raise RuleViolation("add safety steps, or confirm that no hazard applies")


def risk_level(*, card_count: int, expert_ids: list[str], leaving_expert_ids: set[str]) -> str:
    """How exposed a machine is to losing knowledge.

    gap    no knowledge captured at all
    red    every card comes from one person, and that person is leaving
    amber  every card comes from one person (not leaving yet)
    green  two or more people have contributed
    """
    if card_count == 0:
        return "gap"
    experts = set(expert_ids)
    if len(experts) >= 2:
        return "green"
    return "red" if experts & leaving_expert_ids else "amber"


def check_can_edit_card(*, status: str, expert_id: str, editor: Approver, card: Card) -> None:
    """Fixing a draft: the person who recorded it, or any supervisor, before it is verified.
    A verified card is frozen: changing it would make the green tick a lie."""
    if status == "verified":
        raise RuleViolation("a verified card cannot be edited")
    if editor.role != "supervisor" and editor.id != expert_id:
        raise PermissionDenied("only the expert or a supervisor can edit this draft")
    if not card.steps:
        raise RuleViolation("a card needs at least one step")


def check_can_manage_card_media(*, expert_id: str, editor: Approver) -> None:
    if editor.role != "supervisor" and editor.id != expert_id:
        raise PermissionDenied("only the expert or a supervisor can change a card's photos")
