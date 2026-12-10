"""Versioned authenticated storage. Key material is provisioned outside the database."""

import base64
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from nacl.exceptions import CryptoError
from nacl.secret import Aead
from sqlalchemy import JSON, Text
from sqlalchemy.types import TypeDecorator

from app.core.config import settings

MAGIC = b"SGSST\x01"


class ProtectionError(ValueError):
    pass


@lru_cache(maxsize=1)
def load_keyring():
    try:
        path = Path(settings.DATA_KEYRING_FILE)
        if (
            not path.is_file()
            or path.stat().st_mode & 0o027
            or path.resolve().is_relative_to(Path(settings.UPLOAD_DIR).resolve())
        ):
            raise ValueError
        keys = [base64.b64decode(line, validate=True) for line in path.read_bytes().splitlines() if line]
        if not keys or any(len(key) != Aead.KEY_SIZE for key in keys):
            raise ValueError
        return {hashlib.sha256(k).digest()[:16]: Aead(k) for k in keys}
    except (ValueError, OSError):
        raise ProtectionError("No se pudo cargar el llavero de cifrado configurado") from None


def encrypt(data: bytes, purpose: str) -> bytes:
    key_id, box = next(iter(load_keyring().items()))
    header = MAGIC + key_id
    return header + box.encrypt(data, header + purpose.encode())


def decrypt(data: bytes, purpose: str) -> bytes:
    end = len(MAGIC) + 16
    if not data.startswith(MAGIC):
        raise ProtectionError("Contenido privado sin formato autenticado")
    try:
        box = load_keyring()[data[len(MAGIC) : end]]
        return box.decrypt(data[end:], data[:end] + purpose.encode())
    except (KeyError, CryptoError, ValueError):
        raise ProtectionError("No se pudo verificar el contenido privado") from None


class ProtectedValue(TypeDecorator):
    """Keep approval and signing metadata queryable while encrypting sensitive values."""

    impl = Text
    cache_ok = True

    def __init__(self, purpose, json_column=False):
        self.purpose = purpose
        self.json_column = json_column
        super().__init__()

    def load_dialect_impl(self, dialect):
        return dialect.type_descriptor(JSON(none_as_null=True) if self.json_column else Text())

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        data = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()
        sealed = base64.b64encode(encrypt(data, self.purpose)).decode("ascii")
        if self.purpose == "official_minutes.snapshot":
            # Existing PostgreSQL guards use just this projection to enforce the roster.
            return {"sealed": sealed, "signers": [{"user_id": s["user_id"]} for s in value["signers"]]}
        return sealed

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        signed_snapshot = self.purpose == "official_minutes.snapshot"
        try:
            sealed = value["sealed"] if signed_snapshot else value
            result = json.loads(decrypt(base64.b64decode(sealed, validate=True), self.purpose))
            if signed_snapshot and value["signers"] != [{"user_id": s["user_id"]} for s in result["signers"]]:
                raise ValueError
            return result
        except (ValueError, TypeError, KeyError):
            raise ProtectionError("Valor privado ilegible") from None


# Column encoding also used by the offline, transactional 0013 upgrade.
PROTECTED_COLUMNS = {
    "employee_profiles": (
        "datos_sociodemograficos",
        "datos_salud",
        "contrato_modalidad",
        "datos_psicosociales",
        "arl_info",
    ),
    "safety_reports": ("classification", "location", "description", "decision_reason", "days_granted"),
    "meeting_minutes": ("content",),
    "meeting_summaries": ("content",),
    "meeting_document_revisions": ("content",),
    "official_minutes": ("snapshot",),
}
