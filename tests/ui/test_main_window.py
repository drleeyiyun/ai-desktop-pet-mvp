from pathlib import Path
import base64

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox

from arcueid_pet.core.config import CharacterConfig
from arcueid_pet.ui.main_window import MainWindow

# 1x1 PNG (valid) for pixmap load tests
_MINI_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def make_config() -> CharacterConfig:
    return CharacterConfig.model_validate(
        {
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
    )


class FakeService:
    def send_user_message(self, text: str):
        class Result:
            assistant_text = "Nice to see you."
            emotion = "happy"
            audio = b"audio-bytes"
            error = None
            portrait_sequence = None

        return Result()


class FakeAudio:
    played: bytes | None = None

    def play(self, audio: bytes) -> None:
        self.played = audio


def test_main_window_sends_message_and_displays_reply(qtbot, tmp_path: Path) -> None:
    assets = tmp_path / "assets" / "characters" / "nanami"
    assets.mkdir(parents=True)
    for name in ("neutral", "happy"):
        (assets / f"{name}.png").write_bytes(_MINI_PNG)

    audio = FakeAudio()
    window = MainWindow(make_config(), FakeService(), audio, project_root=tmp_path)
    qtbot.addWidget(window)

    pm0 = window.portrait_label.pixmap()
    assert pm0 is not None and not pm0.isNull()

    window.input_box.setText("Hello")
    qtbot.mouseClick(window.send_button, Qt.MouseButton.LeftButton)

    assert "Hello" in window.chat_log.toPlainText()
    assert "Nice to see you." in window.chat_log.toPlainText()
    assert audio.played == b"audio-bytes"
    pm1 = window.portrait_label.pixmap()
    assert pm1 is not None and not pm1.isNull()


def test_main_window_shows_disabled_vision_toggle_when_vision_yaml_disabled(
    qtbot, tmp_path: Path
) -> None:
    assets = tmp_path / "assets" / "characters" / "nanami"
    assets.mkdir(parents=True)
    for name in ("neutral", "happy"):
        (assets / f"{name}.png").write_bytes(_MINI_PNG)

    character = CharacterConfig.model_validate(
        {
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
            "vision": {"enabled": False},
        }
    )
    window = MainWindow(
        character, FakeService(), FakeAudio(), project_root=tmp_path
    )
    qtbot.addWidget(window)

    cb = window.findChild(QCheckBox, "vision_reactions_checkbox")
    assert cb is not None
    assert cb.isChecked() is False
    assert cb.isEnabled() is False
