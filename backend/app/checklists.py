"""What a complete card needs, per type, in the order we prefer to ask.

Code (not the AI) walks this list, so the interview always terminates and never asks the same
thing twice. The AI only judges what is already covered and phrases the question.
"""

from app.schemas import CardType

# (key, what it means: shown to the AI)
CHECKLISTS: dict[CardType, list[tuple[str, str]]] = {
    CardType.FIX: [
        ("problem", "What was going wrong: what the machine did or showed."),
        ("fix_done", "What the expert actually did to fix it."),
        (
            "safety",
            "Safety and isolation steps to do before touching the machine (power off, lock, wait).",
        ),
        (
            "how_known",
            "How the expert knew where to look first: what they heard, felt, smelled or saw, and why they checked this part before others.",
        ),
        ("cause", "The real cause of the fault, in their words."),
        (
            "step_reasons",
            "The reason behind the important steps (for example why wait, why this order).",
        ),
        ("verify_fixed", "How to confirm the machine is really fixed."),
        (
            "kit_time",
            "Tools, spare parts and protective gear needed, and roughly how long it takes.",
        ),
        ("if_not_fixed", "What to do, or whom to call, if these steps do not solve it."),
    ],
    CardType.SETUP: [
        ("safety", "Safety steps before starting the setup."),
        ("tools_fixtures", "Tools, fixtures, programs and the part number or job."),
        (
            "settings_vs_manual",
            "Settings that differ from the manual or from what a newcomer would assume.",
        ),
        ("step_reasons", "The reason behind the important steps and their order."),
        ("first_part_check", "What to check on the first part before running the batch."),
        ("skip_consequence", "What goes wrong if an important step is skipped."),
        ("time_taken", "Roughly how long the setup takes and how experienced the person must be."),
    ],
    CardType.TUNING: [
        ("problem_seen", "What problem was seen in the parts or the process."),
        ("setting_change", "Which setting was changed, from what value to what value."),
        ("why", "Why this change fixes the problem."),
        ("undo_when", "When to change the setting back."),
    ],
}


def items_for(card_type: CardType) -> list[tuple[str, str]]:
    return CHECKLISTS[card_type]
