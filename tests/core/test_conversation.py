from dataclasses import dataclass

from arcueid_pet.core.config import CharacterConfig
from arcueid_pet.core.conversation import ConversationService
from arcueid_pet.core.ports import ChatMessage, LLMPort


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
        return b"audio-bytes"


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


def test_sends_user_message_to_llm_and_queues_tts() -> None:
    llm = FakeLLM("[emotion:happy] Nice to see you.")
    tts = FakeTTS()
    service = ConversationService(make_config(), llm, tts)

    result = service.send_user_message("Hello")

    assert result.assistant_text == "Nice to see you."
    assert result.emotion == "happy"
    assert result.audio == b"audio-bytes"
    assert tts.received_text == "Nice to see you."
    assert llm.received_messages is not None
    assert llm.received_messages[0].role == "system"
    assert llm.received_messages[-1].content == "Hello"


def test_llm_failure_does_not_append_assistant_message() -> None:
    class BrokenLLM:
        def complete(self, messages: list[ChatMessage]) -> str:
            raise RuntimeError("network down")

    service = ConversationService(make_config(), BrokenLLM(), FakeTTS())

    result = service.send_user_message("Hello")

    assert result.assistant_text == ""
    assert result.error == "LLM request failed: network down"
    assert [message.role for message in service.history] == ["user"]


def test_tts_failure_keeps_assistant_message_and_returns_error() -> None:
    class BrokenTTS:
        def synthesize(self, text: str) -> bytes:
            raise RuntimeError("tts down")

    service = ConversationService(
        make_config(),
        FakeLLM("[emotion:happy] Nice to see you."),
        BrokenTTS(),
    )

    result = service.send_user_message("Hello")

    assert result.assistant_text == "Nice to see you."
    assert result.emotion == "happy"
    assert result.audio is None
    assert result.error == "TTS request failed: tts down"
    assert [message.role for message in service.history] == ["user", "assistant"]
