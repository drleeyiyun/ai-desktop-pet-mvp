from pathlib import Path

import pytest
from pydantic import ValidationError

from arcueid_pet.core.config import CharacterConfig, VisionConfig, load_character_config


def test_vision_defaults_disabled() -> None:
    v = VisionConfig()
    assert v.enabled is False


def test_character_without_vision_key_loads() -> None:
    raw = {
        "id": "x",
        "display_name": "X",
        "system_prompt": "Hi",
        "default_emotion": "neutral",
        "emotions": ["neutral"],
        "portraits": {"neutral": "a.png"},
        "tts": {"endpoint": "http://127.0.0.1:1/tts", "voice": "v", "format": "wav"},
        "llm": {"base_url": "https://api.example.com/v1", "api_key": "k", "model": "m"},
    }
    c = CharacterConfig.model_validate(raw)
    assert c.vision is None


def test_character_with_vision_enabled(tmp_path: Path) -> None:
    p = tmp_path / "c.yaml"
    p.write_text(
        """
id: v
display_name: V
system_prompt: Hi
default_emotion: neutral
emotions: [neutral]
portraits: { neutral: a.png }
tts: { endpoint: http://127.0.0.1:1/tts, voice: v, format: wav }
llm: { base_url: https://api.example.com/v1, api_key: k, model: m }
vision:
  enabled: true
  capture_interval_seconds: 45
  capture_mode: full_screen
  max_edge_px: 512
  jpeg_quality: 80
  min_seconds_between_auto_replies: 120
  max_auto_replies_per_hour: 10
  scene_system_prompt: Describe the screen briefly.
  digest_max_chars: 400
""".strip(),
        encoding="utf-8",
    )
    c = load_character_config(p)
    assert c.vision is not None
    assert c.vision.enabled is True
    assert c.vision.capture_interval_seconds == 45
    assert c.vision.capture_mode == "full_screen"


def test_character_vision_optional_describe_llm(tmp_path: Path) -> None:
    p = tmp_path / "c.yaml"
    p.write_text(
        """
id: v
display_name: V
system_prompt: Hi
default_emotion: neutral
emotions: [neutral]
portraits: { neutral: a.png }
tts: { endpoint: http://127.0.0.1:1/tts, voice: v, format: wav }
llm: { base_url: https://api.deepseek.com, api_key: k1, model: deepseek-v4-flash }
vision:
  enabled: true
  llm:
    base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
    api_key: k2
    model: qwen-vl-plus
""".strip(),
        encoding="utf-8",
    )
    c = load_character_config(p)
    assert c.vision is not None
    assert c.vision.llm is not None
    assert c.vision.llm.model == "qwen-vl-plus"
    assert c.vision.llm.api_key == "k2"
    assert c.llm.api_key == "k1"


def test_rejects_unknown_vision_field() -> None:
    with pytest.raises(ValidationError, match="unexpected"):
        VisionConfig.model_validate({"enabled": True, "unexpected": 1})


def test_capture_screen_index_defaults_and_yaml(tmp_path: Path) -> None:
    assert VisionConfig().capture_screen_index == 0
    p = tmp_path / "c.yaml"
    p.write_text(
        """
id: v
display_name: V
system_prompt: Hi
default_emotion: neutral
emotions: [neutral]
portraits: { neutral: a.png }
tts: { endpoint: http://127.0.0.1:1/tts, voice: v, format: wav }
llm: { base_url: https://api.example.com/v1, api_key: k, model: m }
vision:
  enabled: true
  capture_screen_index: 1
""".strip(),
        encoding="utf-8",
    )
    c = load_character_config(p)
    assert c.vision is not None
    assert c.vision.capture_screen_index == 1
