from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from arcueid_pet.core.config import CharacterConfig
from arcueid_pet.core.conversation import ConversationService
from arcueid_pet.core.ports import ChatMessage, LLMPort, McpToolRuntimePort


@dataclass
class FakeMcpRuntime(McpToolRuntimePort):
    started: bool = False

    def start(self) -> None:
        self.started = True

    def stop(self) -> None:
        self.started = False

    def openai_tools_payload(self) -> list[dict[str, object]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "srv__echo",
                    "description": "Echo args as JSON string.",
                    "parameters": {
                        "type": "object",
                        "properties": {"q": {"type": "string"}},
                    },
                },
            }
        ]

    def call_tool(self, openai_function_name: str, arguments: dict[str, object]) -> str:
        assert openai_function_name == "srv__echo"
        return f"echo:{arguments.get('q', '')}"


@dataclass
class FakeLLMWithTools:
    """Implements ``complete`` for plain path and ``complete_raw`` for MCP loop tests."""

    steps: list[dict[str, Any]] = field(default_factory=list)

    def complete(self, messages: list[ChatMessage]) -> str:
        raise AssertionError("MCP path should use complete_raw")

    def complete_raw(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None,
    ) -> dict[str, Any]:
        assert tools is not None
        return dict(self.steps.pop(0))


@dataclass
class FakeTTS:
    def synthesize(self, text: str) -> bytes:
        return b"a"


def _character_with_mcp() -> CharacterConfig:
    return CharacterConfig.model_validate(
        {
            "id": "t",
            "display_name": "T",
            "system_prompt": "You are a pet.",
            "default_emotion": "neutral",
            "emotions": ["neutral", "happy"],
            "portraits": {"neutral": "n.png", "happy": "h.png"},
            "tts": {"endpoint": "http://127.0.0.1:1/tts", "voice": "v", "format": "wav"},
            "llm": {"base_url": "https://api.example.com/v1", "api_key": "k", "model": "m"},
            "mcp": {
                "enabled": True,
                "max_tool_rounds": 4,
                "servers": [{"name": "srv", "command": "python", "args": ["-c", "0"]}],
            },
        }
    )


def test_tool_loop_then_tts() -> None:
    llm = FakeLLMWithTools(
        steps=[
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "c1",
                        "type": "function",
                        "function": {"name": "srv__echo", "arguments": '{"q": "x"}'},
                    }
                ],
            },
            {"role": "assistant", "content": "[emotion:happy] Got it."},
        ]
    )
    mcp = FakeMcpRuntime()
    svc = ConversationService(_character_with_mcp(), llm, FakeTTS(), mcp_runtime=mcp)

    r = svc.send_user_message("Hi")

    assert r.error is None
    assert r.emotion == "happy"
    assert r.assistant_text == "Got it."
    assert r.audio == b"a"
    roles = [m.role for m in svc.history]
    assert roles == ["user", "assistant", "tool", "assistant"]


def test_tool_round_limit() -> None:
    def _tool_round(tid: str) -> dict[str, Any]:
        return {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": tid,
                    "type": "function",
                    "function": {"name": "srv__echo", "arguments": "{}"},
                }
            ],
        }

    llm = FakeLLMWithTools(steps=[_tool_round("c1"), _tool_round("c2")])
    mcp = FakeMcpRuntime()
    base = _character_with_mcp()
    assert base.mcp is not None
    cfg = base.model_copy(
        update={"mcp": base.mcp.model_copy(update={"max_tool_rounds": 2})},
    )
    svc = ConversationService(cfg, llm, FakeTTS(), mcp_runtime=mcp)

    r = svc.send_user_message("Hi")

    assert r.error is not None
    assert "round limit" in r.error
