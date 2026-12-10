from ipaddress import ip_address, ip_network
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        secrets_dir="/run/secrets" if Path("/run/secrets").is_dir() else None,
        env_file=".env",
        extra="ignore",
        hide_input_in_errors=True,
    )

    CHECK_RUNTIME_ROLE: bool = False
    AUTH_JWT_SECRET: str = Field(min_length=32, repr=False)
    DATA_KEYRING_FILE: str = "/run/secrets/secure_place_data_keys"
    AUTH_JWT_ALGORITHM: Literal["HS256"] = "HS256"
    AUTH_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=1, le=1440)
    LOGIN_WINDOW_SECONDS: int = Field(default=300, ge=1, le=86400)
    LOGIN_ACCOUNT_LIMIT: int = Field(default=8, ge=1, le=1000)
    LOGIN_SOURCE_LIMIT: int = Field(default=80, ge=1, le=10000)
    DATABASE_URL: str = Field(validation_alias="AUTH_DATABASE_URL", repr=False)
    UPLOAD_DIR: str = "/data/uploads"
    MAX_UPLOAD_BYTES: int = 10_000_000
    WHISPER_MODEL_SIZE: str = "small"
    WHISPER_MODEL_CACHE_DIR: str = "/tmp/secure-place-whisper"

    LLM_ENDPOINT: str = "http://127.0.0.1:8080"
    LLM_MODEL: str = Field(default="mistral-7b-instruct", min_length=1, max_length=160)
    LLM_TIMEOUT_SECONDS: float = Field(default=120, gt=0, le=600)
    LLM_TEMPERATURE: float = Field(default=0, ge=0, le=1)
    LLM_MAX_TOKENS: int = Field(default=512, ge=1, le=4096)
    LLM_MAX_INPUT_CHARS: int = Field(default=24000, ge=256, le=200000)

    @field_validator("AUTH_JWT_SECRET")
    @classmethod
    def reject_example_secret(cls, value: str) -> str:
        if value.startswith(("replace_with_", "change_this_")):
            raise ValueError("Se requiere un secreto JWT propio")
        return value

    @field_validator("LLM_ENDPOINT")
    @classmethod
    def private_llm_endpoint(cls, value: str) -> str:
        url = urlsplit(value)
        if (
            url.scheme not in {"http", "https"}
            or url.path not in {"", "/"}
            or url.query
            or url.fragment
            or url.username is not None
        ):
            raise ValueError("LLM_ENDPOINT must be a private server origin")
        # Literal addresses avoid sending documents to a public host through DNS or rebinding.
        address = ip_address("127.0.0.1" if url.hostname == "localhost" else (url.hostname or ""))
        private_ranges = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")
        if not address.is_loopback and not any(address in ip_network(network) for network in private_ranges):
            raise ValueError("LLM_ENDPOINT requires a loopback or private network address")
        host = f"[{address}]" if address.version == 6 else str(address)
        return f"{url.scheme}://{host}" + (f":{url.port}" if url.port is not None else "")


settings = Settings()
