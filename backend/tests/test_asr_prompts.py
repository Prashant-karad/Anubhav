import pytest

from app.prompts import render
from app.services.asr import parse_transcribe_output


def test_parse_transcribe_output():
    raw = {
        "results": {
            "language_code": "hi-IN",
            "transcripts": [{"transcript": "फिल्टर साफ किया"}],
            "items": [
                {
                    "type": "pronunciation",
                    "start_time": "0.5",
                    "end_time": "0.9",
                    "alternatives": [{"content": "फिल्टर"}],
                },
                {"type": "punctuation", "alternatives": [{"content": "."}]},
            ],
        }
    }
    t = parse_transcribe_output(raw)
    assert t.text == "फिल्टर साफ किया" and t.language == "hi-IN"
    assert len(t.words) == 1 and t.time_of("फिल्टर साफ") == 0.5


def test_render_fills_placeholders():
    out = render("question", machine="CNC-03", language="hi-IN", item="cause: the real cause")
    assert "CNC-03" in out and "{{" not in out


def test_render_rejects_missing_placeholder():
    with pytest.raises(KeyError):
        render("question", machine="CNC-03")
