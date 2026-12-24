"""Upload validation at the trust boundary. Uploads are kept in memory only (never written to disk)."""
from __future__ import annotations

from fastapi import HTTPException, UploadFile, status

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAGIC = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")


def _is_image(head: bytes) -> bool:
    return head.startswith(MAGIC) or (head[:4] == b"RIFF" and head[8:12] == b"WEBP")


async def read_image(file: UploadFile, max_mb: float) -> bytes:
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Upload a JPEG, PNG or WebP image.")
    limit = int(max_mb * 1024 * 1024)
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"Image is larger than {max_mb:g} MB.")
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The uploaded file is empty.")
    if not _is_image(data[:16]):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "File content is not a JPEG, PNG or WebP image.")
    return data
