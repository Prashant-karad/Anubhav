"""Ready-made sample voices for demos and testing (backend/samples). Off when DEMO_MODE=false."""

import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app.config import Settings, get_settings
from app.deps import current_user

router = APIRouter(prefix="/demo")
SAMPLES = Path(__file__).resolve().parents[2] / "samples"


def _enabled(settings: Settings = Depends(get_settings)) -> None:
    if not settings.demo_mode:
        raise HTTPException(404, "not found")


def _stories() -> dict:
    return json.loads((SAMPLES / "hinglish" / "stories.json").read_text("utf-8"))


@router.get("/samples/{machine_id}")
def samples_for_machine(
    machine_id: str,
    card_type: str,
    _: dict = Depends(current_user),
    settings: Settings = Depends(get_settings),
):
    """The clips of the sample story for this machine, in the order a worker would say them."""
    if not settings.demo_mode:
        return {"story": None, "clips": []}
    for story_id, story in _stories().items():
        folder = SAMPLES / "audio" / story_id
        if story["machine"] == machine_id and story["type"] == card_type and folder.is_dir():
            return {
                "story": story_id,
                "clips": [
                    {"name": name, "text": text, "url": f"/demo/audio/{story_id}/{name}.wav"}
                    for name, text in story["clips"].items()
                    if (folder / f"{name}.wav").is_file()
                ],
            }
    return {"story": None, "clips": []}


@router.get("/audio/{story_id}/{name}.wav", dependencies=[Depends(_enabled)])
def sample_audio(story_id: str, name: str):
    path = (SAMPLES / "audio" / story_id / f"{name}.wav").resolve()
    if (SAMPLES / "audio").resolve() not in path.parents or not path.is_file():
        raise HTTPException(404, "not found")
    return FileResponse(path, media_type="audio/wav")
