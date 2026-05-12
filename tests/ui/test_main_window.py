from pathlib import Path

from PySide6.QtCore import Qt

from arcueid_pet.core.config import CharacterConfig
from arcueid_pet.ui.main_window import MainWindow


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

        return Result()


class FakeAudio:
    played: bytes | None = None

    def play(self, audio: bytes) -> None:
        self.played = audio


def test_main_window_sends_message_and_displays_reply(qtbot) -> None:
    audio = FakeAudio()
    window = MainWindow(make_config(), FakeService(), audio, project_root=Path("/app"))
    qtbot.addWidget(window)

    window.input_box.setText("Hello")
    qtbot.mouseClick(window.send_button, Qt.MouseButton.LeftButton)

    assert "Hello" in window.chat_log.toPlainText()
    assert "Nice to see you." in window.chat_log.toPlainText()
    assert audio.played == b"audio-bytes"
