"""Authenticated local files, bound to the logical storage key, independently of mount point."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import HTTPException, UploadFile

from app.core.config import settings
from app.core.protection import MAGIC, ProtectionError, decrypt, encrypt


def private_path(key: str) -> Path:
    relative = Path(key)
    root = Path(settings.UPLOAD_DIR).resolve()
    target = root / relative
    if relative.is_absolute() or ".." in relative.parts or not relative.parts or target != target.resolve():
        raise OSError("Invalid private storage key")
    return target


def purpose(path: Path) -> str:
    relative = path.relative_to(Path(settings.UPLOAD_DIR).resolve()).as_posix()
    if private_path(relative) != path:
        raise OSError("Invalid private storage path")
    return "file/" + relative


def read_private(path: Path) -> bytes:
    context = purpose(path)
    return decrypt(path.read_bytes(), context)


def write_private(path: Path, data: bytes, *, replace=False, readonly=False):
    encoded = encrypt(data, purpose(path))
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(encoded)
            stream.flush()
            os.fchmod(stream.fileno(), 0o400 if readonly else 0o600)
            os.fsync(stream.fileno())
        if replace:
            os.replace(temporary, path)
        else:
            os.link(temporary, path)
        folder = path.parent
        while True:
            fd = os.open(folder, os.O_DIRECTORY | os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            if not readonly or folder == Path(settings.UPLOAD_DIR).resolve():
                break
            folder = folder.parent
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


async def read_upload(upload: UploadFile, limit: int) -> bytes:
    try:
        data = await upload.read(limit + 1)
    finally:
        await upload.close()
    if len(data) > limit:
        raise HTTPException(413, "Archivo demasiado grande")
    if not data:
        raise HTTPException(400, "Archivo vacío")
    return data


def protect_legacy_files(root: Path) -> int:
    """Offline rollout. Retry after interruption. Authenticate previous runs without rewriting."""
    from hashlib import sha256

    from app.core.protection import load_keyring

    load_keyring()

    if root.resolve() != Path(settings.UPLOAD_DIR).resolve() or not root.is_dir():
        raise OSError("Directorio de archivos privados incorrecto")
    total = 0
    for path in root.rglob("*"):
        if path.is_symlink():
            raise OSError("Enlace inesperado en el almacenamiento")
        if not path.is_file():
            continue
        raw = path.read_bytes()
        content = decrypt(raw, purpose(path)) if raw.startswith(MAGIC) else raw
        parts = path.relative_to(root).parts
        if parts[0] in ("official-minutes", "minutes") and (
            len(parts) != 3 or sha256(content).hexdigest() != parts[1]
        ):
            raise ProtectionError("Huella documental heredada inconsistente")
        if not raw.startswith(MAGIC):
            write_private(path, content, replace=True, readonly=parts[0] == "official-minutes")
            total += 1
    return total
