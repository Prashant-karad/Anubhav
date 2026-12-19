"""Hand-written follow-up questions, used whenever the AI's wording fails the checks, and the
rules for those checks. A wrong or garbled question loses the worker's trust at once."""

import re

LANGUAGE_NAMES = {
    "hi-IN": "Hinglish: spoken Hindi in Devanagari script, keeping English shop words in English",
    "en-IN": "simple spoken Indian English",
    "mr-IN": "spoken Marathi, keeping English shop words in English",
    "ta-IN": "spoken Tamil",
    "te-IN": "spoken Telugu",
    "bn-IN": "spoken Bengali",
    "gu-IN": "spoken Gujarati",
    "kn-IN": "spoken Kannada",
    "ml-IN": "spoken Malayalam",
    "pa-IN": "spoken Punjabi",
}
# Script each language must be written in (first letter block of the Unicode range).
SCRIPTS = {
    "hi-IN": "\u0900-\u097f",
    "mr-IN": "\u0900-\u097f",
    "bn-IN": "\u0980-\u09ff",
    "pa-IN": "\u0a00-\u0a7f",
    "gu-IN": "\u0a80-\u0aff",
    "ta-IN": "\u0b80-\u0bff",
    "te-IN": "\u0c00-\u0c7f",
    "kn-IN": "\u0c80-\u0cff",
    "ml-IN": "\u0d00-\u0d7f",
}

# item: (Hinglish, English)
FALLBACK = {
    "problem": ("Machine में दिक़्क़त क्या हो रही थी?", "What was going wrong with the machine?"),
    "fix_done": ("तो ठीक करने के लिए आपने क्या-क्या किया?", "So what did you do to fix it?"),
    "safety": (
        "हाथ लगाने से पहले safety के लिए क्या किया?",
        "What did you do to stay safe before touching it?",
    ),
    "how_known": ("आपको कैसे पता चला कि गड़बड़ वहीं है?", "How did you know where to look?"),
    "cause": ("ये दिक़्क़त हुई क्यों?", "Why did this problem happen?"),
    "step_reasons": ("ये काम ऐसे ही क्यों किया?", "Why did you do it that way?"),
    "verify_fixed": ("कैसे पक्का किया कि अब ठीक है?", "How did you check it was really fixed?"),
    "kit_time": (
        "कौन से औज़ार लगे, और कितना time लगा?",
        "Which tools did you use, and how long did it take?",
    ),
    "if_not_fixed": (
        "अगर इससे भी ठीक ना हो, तो क्या करें?",
        "If this does not fix it, what should they do?",
    ),
    "tools_fixtures": (
        "कौन से tool, fixture या program लगते हैं?",
        "Which tools, fixtures or program do you need?",
    ),
    "settings_vs_manual": (
        "कौन सी setting manual से अलग रखते हो?",
        "Which setting do you keep different from the manual?",
    ),
    "first_part_check": ("पहले piece में क्या check करते हो?", "What do you check on the first piece?"),
    "skip_consequence": (
        "कोई step छोड़ दें तो क्या बिगड़ता है?",
        "What goes wrong if a step is skipped?",
    ),
    "time_taken": ("इसमें कितना time लगता है?", "How long does this take?"),
    "problem_seen": ("Parts में क्या दिक़्क़त दिख रही थी?", "What problem did you see in the parts?"),
    "setting_change": (
        "कौन सी setting बदली, कितने से कितना?",
        "Which setting did you change, from what to what?",
    ),
    "why": ("उस setting से ठीक क्यों हुआ?", "Why did that change help?"),
    "undo_when": ("Setting वापस कब करनी है?", "When should the setting go back?"),
}


def fallback(item: str, language: str) -> str:
    hindi, english = FALLBACK[item]
    return english if language == "en-IN" else hindi


def acceptable(question: str, language: str) -> bool:
    """Short, a single question, and written in the right script."""
    q = question.strip()
    if not 8 <= len(q) <= 160 or q.count("?") != 1 or not q.endswith("?"):
        return False
    script = SCRIPTS.get(language)
    if script:
        return bool(re.search(f"[{script}]{{2,}}", q))
    letters = [c for c in q if c.isalpha()]
    return bool(letters) and all(c.isascii() for c in letters)
