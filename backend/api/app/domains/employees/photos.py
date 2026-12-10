from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile

from app.core.config import settings
from app.models import EmployeeProfile
from app.storage.private_files import private_path, read_upload, write_private
from app.storage.validation import validate_document

PHOTO_TYPES = {"image/jpeg": (".jpg", "JPEG"), "image/png": (".png", "PNG")}


async def store_profile_photo(profile: EmployeeProfile, upload: UploadFile) -> tuple[str, str | None]:
    declared = PHOTO_TYPES.get(upload.content_type or "")
    if not declared:
        await upload.close()
        raise HTTPException(415, "Profile photo must be JPEG or PNG")

    key = f"{uuid4().hex}{declared[0]}"
    data = await read_upload(upload, settings.MAX_UPLOAD_BYTES)
    validate_document(data, declared[0])
    write_private(private_path(key), data)
    return key, profile.photo_key


def resolve_profile_photo(key: str) -> Path | None:
    target = private_path(key)
    if target.parent != Path(settings.UPLOAD_DIR).resolve() or not target.is_file():
        return None
    return target


def remove_profile_photo(key: str | None) -> None:
    if not key:
        return
    target = resolve_profile_photo(key)
    if target:
        target.unlink(missing_ok=True)
