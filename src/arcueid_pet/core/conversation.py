from dataclasses import dataclass, field

from arcueid_pet.core.config import CharacterConfig
from arcueid_pet.core.emotion import parse_emotion
from arcueid_pet.core.ports import ChatMessage, LLMPort, TTSPort


@dataclass(frozen=True)
class ConversationResult:
    assistant_text: str
    emotion: str
    audio: bytes | None = None
    error: str | None = None


@dataclass
class ConversationService:
    character: CharacterConfig
    llm: LLMPort
    tts: TTSPort
    history: list[ChatMessage] = field(default_factory=list)

    def send_user_message(self, text: str) -> ConversationResult:
        user_message = ChatMessage(role="user", content=text)
        self.history.append(user_message)
        llm_messages = [
            ChatMessage(role="system", content=self.character.system_prompt),
            *self.history,
        ]

        try:
            raw_response = self.llm.complete(llm_messages)
        except Exception as exc:
            return ConversationResult(
                assistant_text="",
                emotion=self.character.default_emotion,
                error=f"LLM request failed: {exc}",
            )

        parsed = parse_emotion(
            raw_response,
            supported_emotions=set(self.character.emotions),
            default_emotion=self.character.default_emotion,
        )
        assistant_message = ChatMessage(role="assistant", content=parsed.visible_text)
        self.history.append(assistant_message)

        try:
            audio = self.tts.synthesize(parsed.visible_text)
        except Exception as exc:
            return ConversationResult(
                assistant_text=parsed.visible_text,
                emotion=parsed.emotion,
                audio=None,
                error=f"TTS request failed: {exc}",
            )

        return ConversationResult(
            assistant_text=parsed.visible_text,
            emotion=parsed.emotion,
            audio=audio,
        )
