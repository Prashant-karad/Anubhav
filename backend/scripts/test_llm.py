"""Run the AI pipeline on a text transcript. Run from backend/:

python -m scripts.test_llm                      # uses samples/fix_cnc03_hi.txt
python -m scripts.test_llm path/to/transcript.txt
"""

import sys
from pathlib import Path

from app.schemas import CardType
from app.services.pipeline import Pipeline

DEFAULT = Path(__file__).resolve().parents[1] / "samples" / "fix_cnc03_hi.txt"


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    text = path.read_text(encoding="utf-8")
    pipeline = Pipeline()

    print("== Interview turn ==")
    turn = pipeline.next_turn(CardType.FIX, "CNC-03 lathe", "", "hi-IN", [text], asked_items=[])
    print(turn.model_dump_json(indent=2, ensure_ascii=False))

    print("\n== Card (after verification) ==")
    card = pipeline.build_card(CardType.FIX, "CNC-03 lathe", "hi-IN", text)
    print(card.model_dump_json(indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
