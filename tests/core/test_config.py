from pathlib import Path

import pytest
from pydantic import ValidationError

from arcueid_pet.core.config import CharacterConfig, load_character_config


def _valid_character_config() -> dict[str, object]:
    return {
        "id": "nanami_local",
        "display_name": "Nanami",
        "system_prompt": "You are Nanami.",
        "default_emotion": "neutral",
        "emotions": ["neutral", "happy"],
        "portraits": {
            "neutral": "assets/characters/nanami/neutral.png",
            "happy": "assets/characters/nanami/happy.png",
        },
        "tts": {
            "endpoint": "http://127.0.0.1:9880/tts",
            "voice": "nanami",
            "format": "wav",
        },
        "llm": {
            "base_url": "https://api.example.com/v1",
            "api_key": "test-key",
            "model": "test-model",
        },
    }


def test_loads_valid_character_config(tmp_path: Path) -> None:
    config_path = tmp_path / "character.yaml"
    config_path.write_text(
        """
id: nanami_local
display_name: Nanami
system_prompt: You are Nanami.
default_emotion: neutral
emotions:
  - neutral
  - happy
portraits:
  neutral: assets/characters/nanami/neutral.png
  happy: assets/characters/nanami/happy.png
tts:
  endpoint: http://127.0.0.1:9880/tts
  voice: nanami
  format: wav
llm:
  base_url: https://api.example.com/v1
  api_key: test-key
  model: test-model
""".strip(),
        encoding="utf-8",
    )

    config = load_character_config(config_path)

    assert config.id == "nanami_local"
    assert config.display_name == "Nanami"
    assert config.default_emotion == "neutral"
    assert config.tts.endpoint == "http://127.0.0.1:9880/tts"
    assert config.llm.model == "test-model"


def test_rejects_default_emotion_missing_from_emotions() -> None:
    with pytest.raises(ValidationError, match="default_emotion"):
        CharacterConfig.model_validate(
            {
                "id": "bad",
                "display_name": "Bad",
                "system_prompt": "Bad.",
                "default_emotion": "angry",
                "emotions": ["neutral"],
                "portraits": {"neutral": "neutral.png"},
                "tts": {
                    "endpoint": "http://127.0.0.1:9880/tts",
                    "voice": "bad",
                    "format": "wav",
                },
                "llm": {
                    "base_url": "https://api.example.com/v1",
                    "api_key": "test-key",
                    "model": "test-model",
                },
            }
        )


@pytest.mark.parametrize(
    ("config_update", "expected_field"),
    [
        ({"unexpected": "value"}, "unexpected"),
        ({"llm": {"timeout_secondes": 1}}, "timeout_secondes"),
    ],
)
def test_rejects_unknown_fields(
    config_update: dict[str, object], expected_field: str
) -> None:
    config = _valid_character_config()
    if "llm" in config_update:
        config["llm"] = {
            **config["llm"],  # type: ignore[arg-type]
            **config_update["llm"],  # type: ignore[arg-type]
        }
    else:
        config.update(config_update)

    with pytest.raises(ValidationError, match=expected_field):
        CharacterConfig.model_validate(config)


def test_rejects_invalid_tts_endpoint() -> None:
    config = _valid_character_config()
    config["tts"] = {
        **config["tts"],  # type: ignore[arg-type]
        "endpoint": "ftp://127.0.0.1/tts",
    }

    with pytest.raises(ValidationError, match="URL"):
        CharacterConfig.model_validate(config)


def test_rejects_missing_non_default_portrait() -> None:
    config = _valid_character_config()
    config["portraits"] = {"neutral": "assets/characters/nanami/neutral.png"}

    with pytest.raises(ValidationError, match="portrait mapping missing"):
        CharacterConfig.model_validate(config)


def test_rejects_missing_default_portrait() -> None:
    with pytest.raises(ValidationError, match="default emotion portrait"):
        CharacterConfig.model_validate(
            {
                "id": "bad",
                "display_name": "Bad",
                "system_prompt": "Bad.",
                "default_emotion": "neutral",
                "emotions": ["neutral"],
                "portraits": {},
                "tts": {
                    "endpoint": "http://127.0.0.1:9880/tts",
                    "voice": "bad",
                    "format": "wav",
                },
                "llm": {
                    "base_url": "https://api.example.com/v1",
                    "api_key": "test-key",
                    "model": "test-model",
                },
            }
        )
