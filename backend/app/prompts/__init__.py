"""Prompt templates live as .md files so they can be tuned without touching code."""

from pathlib import Path

_DIR = Path(__file__).parent


def render(name: str, **variables: str) -> str:
    """Load prompts/<name>.md and replace {{key}} placeholders. Missing keys raise KeyError."""
    text = (_DIR / f"{name}.md").read_text(encoding="utf-8")
    for key, value in variables.items():
        text = text.replace("{{" + key + "}}", value)
    if "{{" in text:
        leftover = text[text.index("{{") : text.index("}}", text.index("{{")) + 2]
        raise KeyError(f"unfilled placeholder {leftover} in prompt {name}")
    return text
