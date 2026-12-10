import re
from functools import lru_cache
from pathlib import Path
from typing import BinaryIO

from fastapi import HTTPException
from faster_whisper import WhisperModel

from app.core.config import settings
from app.storage.private_files import private_path


@lru_cache(maxsize=1)
def _load_model() -> WhisperModel:
    Path(settings.WHISPER_MODEL_CACHE_DIR).mkdir(parents=True, exist_ok=True)
    return WhisperModel(
        settings.WHISPER_MODEL_SIZE,
        device="cpu",
        compute_type="int8",
        local_files_only=True,
        download_root=settings.WHISPER_MODEL_CACHE_DIR,
    )


def transcribe_audio(audio_path: str | Path | BinaryIO) -> str:
    """Run Whisper locally on CPU; the audio is never sent to a remote API."""
    segments, _ = _load_model().transcribe(
        str(audio_path) if isinstance(audio_path, Path) else audio_path, language="es", beam_size=5
    )
    return re.sub(r"\s+", " ", " ".join(segment.text for segment in segments)).strip()


def transcript_path(storage_key: str) -> Path:
    folder = Path(settings.UPLOAD_DIR).resolve() / "transcripts"
    target = private_path(storage_key)
    if target.parent != folder:
        raise HTTPException(404, "Transcript not found")
    return target
