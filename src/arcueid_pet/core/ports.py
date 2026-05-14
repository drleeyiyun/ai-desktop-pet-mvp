from dataclasses import dataclass
from typing import Protocol

from PySide6.QtGui import QImage


@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str = ""
    tool_call_id: str | None = None
    tool_calls: tuple[dict, ...] | None = None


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


class McpToolRuntimePort(Protocol):
    """Optional MCP stdio runtime: OpenAI-shaped tools + execute by prefixed function name."""

    def start(self) -> None:
        """Connect subprocess servers (may block briefly)."""

    def stop(self) -> None:
        """Tear down servers and background loop."""

    def openai_tools_payload(self) -> list[dict[str, object]]:
        """Return OpenAI ``tools`` array entries (``type: function`` / ``function``: name, description, parameters)."""

    def call_tool(self, openai_function_name: str, arguments: dict[str, object]) -> str:
        """Execute one tool; return text (or JSON string) for the ``tool`` chat message."""
