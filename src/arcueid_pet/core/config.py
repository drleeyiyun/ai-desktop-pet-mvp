from pathlib import Path
from typing import Literal, Self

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


class McpServerConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    command: str = Field(min_length=1)
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] | None = None


class McpConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    max_tool_rounds: int = Field(default=8, ge=1, le=64)
    servers: list[McpServerConfig] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_enabled_and_names(self) -> Self:
        if self.enabled and not self.servers:
            raise ValueError("mcp.enabled requires at least one mcp.servers entry")
        names = [s.name for s in self.servers]
        if len(names) != len(set(names)):
            raise ValueError("mcp.servers: duplicate server name")
        return self


class VisionConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    capture_interval_seconds: float = Field(default=60.0, gt=0, le=3600.0)
    capture_mode: Literal["full_screen", "foreground_window"] = "full_screen"
    capture_screen_index: int = Field(
        default=0,
        ge=0,
        le=32,
        description="Which display to capture (0 = first in QGuiApplication.screens(), often primary).",
    )
    max_edge_px: int = Field(default=1024, ge=256, le=4096)
    jpeg_quality: int = Field(default=80, ge=40, le=95)
    min_seconds_between_auto_replies: float = Field(default=90.0, gt=0)
    max_auto_replies_per_hour: int = Field(default=12, ge=1, le=120)
    scene_system_prompt: str = (
        "You describe this monitor screenshot for a desktop pet assistant. "
        "Prioritize large, central content the user is likely focused on: games, video or live streams, "
        "browsers, documents, or IDEs. Do not fixate on small floating windows, narrow sidebars, or a tiny "
        "desktop pet widget unless they clearly occupy most of the frame. At most 4 short sentences, "
        "no markdown, no JSON."
    )
    digest_max_chars: int = Field(default=500, ge=80, le=2000)
    llm: LLMConfig | None = Field(
        default=None,
        description="Screen describe only; chat uses top-level character llm when set.",
    )


class GptSoVitsApiV2Params(BaseModel):
    """GPT-SoVITS: ``api_v2`` HTTP, legacy ``api.py`` HTTP, or Gradio WebUI (``gradio_client``)."""

    model_config = ConfigDict(extra="forbid")

    server_api: Literal["api_v2", "api_legacy", "gradio_http"] = "api_v2"
    ref_audio_path: str
    prompt_lang: str
    text_lang: str
    prompt_text: str = ""
    text_split_method: str = "cut5"
    streaming_mode: bool = False
    gpt_weights_path: str | None = None
    sovits_weights_path: str | None = None
    gradio_gpt_choice: str | None = None
    gradio_sovits_choice: str | None = None
    gradio_how_to_cut: str = "凑四句一切"
    gradio_sample_steps: Literal["4", "8", "16", "32"] = "8"

    @model_validator(mode="after")
    def validate_server_specific_fields(self) -> Self:
        if self.server_api == "api_legacy":
            has_gpt = bool(self.gpt_weights_path)
            has_sov = bool(self.sovits_weights_path)
            if has_gpt ^ has_sov:
                raise ValueError(
                    "gptsovits api_legacy: set both gpt_weights_path and sovits_weights_path for auto set_model, or omit both"
                )
        elif self.server_api == "gradio_http":
            if self.gpt_weights_path or self.sovits_weights_path:
                raise ValueError(
                    "gptsovits gradio_http: file paths are not used; remove gpt_weights_path and sovits_weights_path. "
                    "Use gradio_gpt_choice and gradio_sovits_choice for Web UI dropdown labels, or omit both to skip auto switch."
                )
            has_g = bool(self.gradio_gpt_choice)
            has_s = bool(self.gradio_sovits_choice)
            if has_g ^ has_s:
                raise ValueError(
                    "gptsovits gradio_http: set both gradio_gpt_choice and gradio_sovits_choice, or omit both"
                )
        return self

    def to_request_body(self, text: str, *, media_type: str) -> dict[str, object]:
        return {
            "text": text,
            "text_lang": self.text_lang.lower(),
            "ref_audio_path": self.ref_audio_path,
            "prompt_text": self.prompt_text,
            "prompt_lang": self.prompt_lang.lower(),
            "text_split_method": self.text_split_method,
            "streaming_mode": self.streaming_mode,
            "media_type": media_type,
        }


class TTSConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Literal["http_simple", "gptsovits_api_v2"] = "http_simple"
    endpoint: str
    voice: str | None = None
    format: Literal["wav", "mp3"] = "wav"
    timeout_seconds: float = Field(default=30.0, gt=0)
    gptsovits_api_v2: GptSoVitsApiV2Params | None = None

    @field_validator("endpoint")
    @classmethod
    def endpoint_must_be_url(cls, value: str) -> str:
        TypeAdapter(HttpUrl).validate_python(value)
        return value

    @model_validator(mode="after")
    def validate_provider_fields(self) -> Self:
        if self.provider == "http_simple":
            if not self.voice:
                raise ValueError("tts.voice is required when tts.provider is http_simple")
        elif self.provider == "gptsovits_api_v2":
            if self.gptsovits_api_v2 is None:
                raise ValueError("tts.gptsovits_api_v2 is required when tts.provider is gptsovits_api_v2")
            if self.format != "wav":
                raise ValueError('tts.format must be "wav" for GPT-SoVITS')
        return self


class CharacterConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    display_name: str
    system_prompt: str
    default_emotion: str
    emotions: list[str]
    portraits: dict[str, str]
    portrait_switch_delay_ms: int = Field(
        default=550,
        ge=50,
        le=15000,
        description="Delay between portrait switches when multiple [emotion:…] tags appear.",
    )
    tts: TTSConfig
    llm: LLMConfig
    vision: VisionConfig | None = None
    mcp: McpConfig | None = None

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
