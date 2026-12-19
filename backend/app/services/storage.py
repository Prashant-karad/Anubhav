"""S3 access: presigned upload/download URLs and small object reads/writes."""

import hashlib
import hmac
import secrets
import time
from pathlib import Path
from urllib.parse import urlencode

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from app.config import Settings, get_settings


class Storage:
    def __init__(self, settings: Settings | None = None, client=None):
        self._settings = settings or get_settings()
        # Regional address + signature v4: the default global address makes presigned links
        # redirect for non-US buckets, and browsers refuse a redirect on a cross-origin upload.
        self._client = client or boto3.client(
            "s3",
            region_name=self._settings.aws_region,
            endpoint_url=f"https://s3.{self._settings.aws_region}.amazonaws.com",
            config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
        )

    @property
    def bucket(self) -> str:
        return self._settings.s3_bucket

    def uri(self, key: str) -> str:
        return f"s3://{self.bucket}/{key}"

    def presign_upload(self, key: str, content_type: str, expires: int = 900) -> str:
        """URL the phone can PUT a file to directly, so audio never passes through our API."""
        return self._client.generate_presigned_url(
            "put_object",
            Params={"Bucket": self.bucket, "Key": key, "ContentType": content_type},
            ExpiresIn=expires,
        )

    def presign_download(self, key: str, expires: int = 3600) -> str:
        return self._client.generate_presigned_url(
            "get_object", Params={"Bucket": self.bucket, "Key": key}, ExpiresIn=expires
        )

    def put_bytes(self, key: str, data: bytes, content_type: str) -> None:
        self._client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)

    def get_bytes(self, key: str) -> bytes:
        return self._client.get_object(Bucket=self.bucket, Key=key)["Body"].read()

    def get_bytes_or_none(self, key: str) -> bytes | None:
        try:
            return self.get_bytes(key)
        except ClientError as exc:
            if exc.response["Error"]["Code"] in {"NoSuchKey", "404"}:
                return None
            raise


class LocalStorage:
    """Same interface as Storage, but files live in a folder on this computer.

    Used when S3 is not available. The phone cannot talk to a folder, so "presigned" links point
    back at our own API (/files/...) and carry a signature and expiry, just like S3 links do.
    """

    def __init__(self, settings: Settings | None = None):
        self._settings = settings or get_settings()
        self.root = Path(self._settings.local_storage_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        # links stop working when the server restarts; fine for 15-minute upload links
        self._secret = (self._settings.s3_bucket or "local") + secrets.token_hex(16)

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if self.root not in path.parents:  # blocks keys like "../../etc/passwd"
            raise ValueError("invalid storage key")
        return path

    def _sign(self, method: str, key: str, expires: int) -> str:
        message = f"{method}:{key}:{expires}".encode()
        return hmac.new(self._secret.encode(), message, hashlib.sha256).hexdigest()

    def verify(self, method: str, key: str, expires: int, signature: str) -> bool:
        ok = hmac.compare_digest(self._sign(method, key, expires), signature)
        return ok and expires > time.time()

    def _link(self, method: str, key: str, ttl: int) -> str:
        expires = int(time.time()) + ttl
        query = urlencode({"exp": expires, "sig": self._sign(method, key, expires)})
        return f"/files/{key}?{query}"  # relative: the web app adds the API address

    def presign_upload(self, key: str, content_type: str, expires: int = 900) -> str:
        return self._link("PUT", key, expires)

    def presign_download(self, key: str, expires: int = 3600) -> str:
        return self._link("GET", key, expires)

    def put_bytes(self, key: str, data: bytes, content_type: str = "") -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def get_bytes(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def get_bytes_or_none(self, key: str) -> bytes | None:
        path = self._path(key)
        return path.read_bytes() if path.is_file() else None


def make_storage(settings: Settings | None = None) -> "Storage | LocalStorage":
    s = settings or get_settings()
    return LocalStorage(s) if s.storage_backend == "local" else Storage(s)
