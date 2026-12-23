"""Where uploaded files live. Add another provider by writing a class with these three methods."""
import shutil
from pathlib import Path
from typing import Protocol

from ..core.config import get_settings


class Storage(Protocol):
    name: str
    def put(self, key: str, data: bytes, mime: str) -> None: ...
    def get(self, key: str) -> bytes | None: ...
    def delete_folder(self, folder: str) -> None: ...


class LocalStorage:
    """Development only. Vercel's disk is temporary, so production requires S3-compatible storage."""
    name = "local"

    def __init__(self):
        self.root = Path(get_settings().local_storage_dir).resolve()

    def _path(self, key: str) -> Path:
        p = (self.root / key).resolve()
        if not p.is_relative_to(self.root):
            raise ValueError("bad storage key")
        return p

    def put(self, key, data, mime):
        p = self._path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)

    def get(self, key):
        p = self._path(key)
        return p.read_bytes() if p.is_file() else None

    def delete_folder(self, folder):
        shutil.rmtree(self._path(folder), ignore_errors=True)


class S3Storage:
    """Cloudflare R2, Supabase Storage, Backblaze B2, AWS S3 ... anything that speaks S3. Keep the bucket private."""
    name = "s3"

    def __init__(self):
        import boto3
        from botocore.config import Config
        c = get_settings()
        self.bucket = c.s3_bucket
        self.client = boto3.client("s3", endpoint_url=c.s3_endpoint_url or None, aws_access_key_id=c.s3_access_key_id,
                                   aws_secret_access_key=c.s3_secret_access_key, region_name=c.s3_region,
                                   config=Config(request_checksum_calculation="when_required", response_checksum_validation="when_required",
                                                 connect_timeout=8, read_timeout=20))

    def put(self, key, data, mime):
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=mime)

    def get(self, key):
        try:
            return self.client.get_object(Bucket=self.bucket, Key=key)["Body"].read()
        except self.client.exceptions.NoSuchKey:
            return None

    def delete_folder(self, folder):
        found = self.client.list_objects_v2(Bucket=self.bucket, Prefix=folder + "/").get("Contents", [])
        for o in found:
            self.client.delete_object(Bucket=self.bucket, Key=o["Key"])


_cache: dict[str, Storage] = {}


def get_storage(name: str | None = None) -> Storage:
    name = name or get_settings().storage_backend
    if name not in _cache:
        _cache[name] = {"local": LocalStorage, "s3": S3Storage}[name]()
    return _cache[name]
