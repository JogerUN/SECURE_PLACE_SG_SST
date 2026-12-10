from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, SecretStr

from app.core.schemas import StrictInputModel

PublicKey = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$", max_length=64)]
Signature = Annotated[str, Field(pattern=r"^[0-9a-f]{128}$", max_length=128)]


class KeyRevocation(StrictInputModel):
    password: SecretStr = Field(max_length=128)
    public_key: PublicKey


class KeyEnrollment(KeyRevocation):
    proof: Signature


class MinutesSignatureInput(StrictInputModel):
    public_key: PublicKey
    signature: Signature


class SignedEvidence(MinutesSignatureInput):
    user_id: int
    signed_at: datetime
    signed_message: str


class OfficialRecord(BaseModel):
    status: Literal["awaiting_signatures", "ready_to_finalize", "formalized"]
    version: str
    snapshot: dict
    snapshot_sha256: str
    pdf_sha256: str
    algorithm: Literal["Ed25519"] = "Ed25519"
    prepared_by: int
    prepared_at: datetime
    finalized_by: int | None
    finalized_at: datetime | None
    signatures: list[SignedEvidence]
    missing_signer_ids: list[int]
    message_to_sign: str | None
