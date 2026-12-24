"""The private bucket for videos (Cloudflare R2, AWS S3 …). The browser sends and plays the file directly with a signed link that ends by itself."""
from functools import lru_cache

from fastapi import HTTPException

from ..core.config import get_settings

LINK_SECONDS = 3600


def ready() -> bool:
    c = get_settings()
    return bool(c.s3_bucket and c.s3_access_key_id and c.s3_secret_access_key)


@lru_cache
def client():
    import boto3
    from botocore.config import Config
    c = get_settings()
    return boto3.client("s3", endpoint_url=c.s3_endpoint_url or None, aws_access_key_id=c.s3_access_key_id, aws_secret_access_key=c.s3_secret_access_key, region_name=c.s3_region,
                        config=Config(signature_version="s3v4", request_checksum_calculation="when_required", response_checksum_validation="when_required", connect_timeout=8, read_timeout=20, s3={"addressing_style": "path"} if c.s3_endpoint_url else {}))


def upload_link(key: str, mime: str, size: int) -> str:
    # The exact size and type are part of the signature, so the link cannot be used for anything else.
    return client().generate_presigned_url("put_object", Params={"Bucket": get_settings().s3_bucket, "Key": key, "ContentType": mime, "ContentLength": size}, ExpiresIn=LINK_SECONDS * 3)


def watch_link(key: str, mime: str) -> str:
    return client().generate_presigned_url("get_object", Params={"Bucket": get_settings().s3_bucket, "Key": key, "ResponseContentType": mime, "ResponseContentDisposition": "inline", "ResponseCacheControl": "private, no-store"}, ExpiresIn=LINK_SECONDS)


def look(key: str) -> tuple[int, bytes] | None:
    """Size and first bytes of the file, or None when it never arrived."""
    from botocore.exceptions import BotoCoreError, ClientError
    try:
        r = client().get_object(Bucket=get_settings().s3_bucket, Key=key, Range="bytes=0-63")
        return int(r["ContentRange"].rsplit("/", 1)[1]), r["Body"].read()
    except ClientError:
        return None
    except BotoCoreError:
        raise HTTPException(502, "The video storage does not answer. Please try again.")


def remove(key: str) -> None:
    from botocore.exceptions import BotoCoreError, ClientError
    try:
        client().delete_object(Bucket=get_settings().s3_bucket, Key=key)
    except (BotoCoreError, ClientError):
        raise HTTPException(502, "The video storage does not answer. Please try again.")


def cors_rules() -> list[dict]:
    return [{"AllowedOrigins": [get_settings().app_url], "AllowedMethods": ["PUT", "GET", "HEAD"], "AllowedHeaders": ["content-type"], "MaxAgeSeconds": 3600}]


def allow_website() -> bool:
    """Tells the bucket that our website may send files. Some keys are not allowed to do this; then the developer pastes the rule by hand."""
    try:
        client().put_bucket_cors(Bucket=get_settings().s3_bucket, CORSConfiguration={"CORSRules": cors_rules()})
        return True
    except Exception:
        return False
