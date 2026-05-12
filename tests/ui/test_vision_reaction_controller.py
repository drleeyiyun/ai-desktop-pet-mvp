from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtGui import QImage

from arcueid_pet.core.config import CharacterConfig
from arcueid_pet.core.conversation import ConversationService
from arcueid_pet.core.ports import ChatMessage, ScreenCapturePort, VisionDescribePort
from arcueid_pet.core.scene_reaction_policy import SceneReactionPolicy
from arcueid_pet.ui.vision_reaction_controller import VisionReactionController


@dataclass
class FakeLLM:
    response: str
    received_messages: list[ChatMessage] | None = None

    def complete(self, messages: list[ChatMessage]) -> str:
        self.received_messages = messages
        return self.response


@dataclass
class FakeTTS:
    received_text: str | None = None

    def synthesize(self, text: str) -> bytes:
        self.received_text = text
        return b"fake-audio"


class FakeScreenCapture(ScreenCapturePort):
    def capture_primary_screen_image(self) -> QImage:
        img = QImage(32, 32, QImage.Format.Format_RGB32)
        img.fill(0x00FF00)
        return img


class FakeVision(VisionDescribePort):
    def __init__(self, digest: str) -> None:
        self._digest = digest
        self.calls = 0

    def describe_screen(self, *, image_jpeg: bytes, user_instruction: str) -> str:
        self.calls += 1
        assert image_jpeg.startswith(b"\xff\xd8")
        assert user_instruction
        return self._digest


def _character_with_vision() -> CharacterConfig:
    return CharacterConfig.model_validate(
        {
            "id": "vision_test",
            "display_name": "Tester",
            "system_prompt": "You are a test pet.",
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
            "vision": {
                "enabled": True,
                "capture_interval_seconds": 0.05,
                "capture_mode": "full_screen",
                "max_edge_px": 256,
                "jpeg_quality": 80,
                "min_seconds_between_auto_replies": 1.0,
                "max_auto_replies_per_hour": 99,
            },
        }
    )


def test_one_timer_tick_triggers_conversation_assistant_turn(qtbot) -> None:
    digest = "A solid green rectangle fills the viewport."
    llm = FakeLLM("[emotion:happy] Cute green test pattern!")
    tts = FakeTTS()
    character = _character_with_vision()
    service = ConversationService(character, llm, tts)
    policy = SceneReactionPolicy(
        min_seconds_between_auto_replies=0.0,
        max_auto_replies_per_hour=99,
        similarity_skip_threshold=None,
    )
    vision = FakeVision(digest)
    controller = VisionReactionController(
        character,
        service,
        FakeScreenCapture(),
        vision,
        policy,
    )

    received: list[tuple[str, object]] = []

    def on_ready(preview: str, result: object) -> None:
        received.append((preview, result))

    controller.reaction_ready.connect(on_ready)
    controller.start()

    qtbot.waitUntil(lambda: len(received) > 0, timeout=10_000)
    controller.stop()

    assert vision.calls == 1
    assert len(received) == 1
    preview, result = received[0]
    assert digest.startswith(preview) or preview in digest
    assert getattr(result, "error", None) is None
    assert getattr(result, "assistant_text") == "Cute green test pattern!"
    assert getattr(result, "emotion") == "happy"

    roles = [m.role for m in service.history]
    assert roles == ["user", "assistant"]
    assert service.history[0].content.startswith("[Scene observation]")
    assert digest in service.history[0].content
    assert llm.received_messages is not None
    assert llm.received_messages[-1].role == "user"
    assert digest in llm.received_messages[-1].content
