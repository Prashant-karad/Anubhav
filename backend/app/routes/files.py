"""Serves the local-storage folder when S3 is not used (STORAGE_BACKEND=local).

The links are signed and expire, so the folder is not open to the world; the signature is the
permission, exactly like an S3 presigned URL.
"""

import mimetypes

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.deps import get_storage
from app.services.storage import LocalStorage

router = APIRouter()
MAX_UPLOAD = 25 * 1024 * 1024
TYPES = {
    ".webm": "audio/webm",
    ".m4a": "audio/mp4",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
}


def _local(storage=Depends(get_storage)) -> LocalStorage:
    if not isinstance(storage, LocalStorage):
        raise HTTPException(404, "not found")
    return storage


@router.put("/files/{key:path}", status_code=200)
async def put_file(key: str, exp: int, sig: str, request: Request, storage=Depends(_local)):
    if not storage.verify("PUT", key, exp, sig):
        raise HTTPException(403, "link expired or invalid")
    body = await request.body()
    if len(body) > MAX_UPLOAD:
        raise HTTPException(413, "file too large")
    storage.put_bytes(key, body)
    return Response(status_code=200)


@router.get("/files/{key:path}")
def get_file(key: str, exp: int, sig: str, storage=Depends(_local)):
    if not storage.verify("GET", key, exp, sig):
        raise HTTPException(403, "link expired or invalid")
    data = storage.get_bytes_or_none(key)
    if data is None:
        raise HTTPException(404, "not found")
    suffix = "." + key.rsplit(".", 1)[-1].lower()
    media = TYPES.get(suffix) or mimetypes.guess_type(key)[0] or "application/octet-stream"
    return Response(data, media_type=media)
