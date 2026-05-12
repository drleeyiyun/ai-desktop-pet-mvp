from dataclasses import dataclass
from typing import Protocol

from PySide6.QtGui import QImage


@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str


class LLMPort(Protocol):
    def complete(self, messages: list[ChatMessage]) -> str:
        raise NotImplementedError


class TTSPort(Protocol):
    def synthesize(self, text: str) -> bytes:
        raise NotImplementedError


class VisionDescribePort(Protocol):
    def describe_screen(self, *, image_jpeg: bytes, user_instruction: str) -> str:
        ...


class ScreenCapturePort(Protocol):
    def capture_primary_screen_image(self) -> QImage:
        ...
