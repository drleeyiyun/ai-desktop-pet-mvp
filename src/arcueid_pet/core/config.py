from pathlib import Path
from typing import Literal

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    TypeAdapter,
    field_validator,
    model_validator,
)


class LLMConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base_url: str
    api_key: str
    model: str
    timeout_seconds: float = Field(default=30.0, gt=0)


class TTSConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    endpoint: str
    voice: str
    format: Literal["wav", "mp3"] = "wav"
    timeout_seconds: float = Field(default=30.0, gt=0)

    @field_validator("endpoint")
    @classmethod
    def endpoint_must_be_url(cls, value: str) -> str:
        TypeAdapter(HttpUrl).validate_python(value)
        return value


class CharacterConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    display_name: str
    system_prompt: str
    default_emotion: str
    emotions: list[str]
    portraits: dict[str, str]
    tts: TTSConfig
    llm: LLMConfig

    @model_validator(mode="after")
    def validate_emotions(self) -> "CharacterConfig":
        if self.default_emotion not in self.emotions:
            raise ValueError("default_emotion must appear in emotions")
        if self.default_emotion not in self.portraits:
            raise ValueError("default emotion portrait must be configured")
        missing_portraits = [emotion for emotion in self.emotions if emotion not in self.portraits]
        if missing_portraits:
            missing = ", ".join(missing_portraits)
            raise ValueError(f"portrait mapping missing for emotions: {missing}")
        return self


def load_character_config(path: Path) -> CharacterConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return CharacterConfig.model_validate(raw)
