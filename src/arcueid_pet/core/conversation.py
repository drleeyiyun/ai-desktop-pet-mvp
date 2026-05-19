from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from arcueid_pet.core.config import CharacterConfig
from arcueid_pet.core.emotion import parse_emotion
from arcueid_pet.core.openai_message_format import (
    assistant_text_from_api_message,
    chat_message_from_api_assistant,
    chat_messages_to_openai,
)
from arcueid_pet.core.ports import ChatMessage, LLMPort, McpToolRuntimePort, TTSPort


@dataclass(frozen=True)
class ConversationResult:
    assistant_text: str
    emotion: str
    audio: bytes | None = None
    error: str | None = None
    portrait_sequence: tuple[str, ...] | None = None


@dataclass
class ConversationService:
    character: CharacterConfig
    llm: LLMPort
    tts: TTSPort
    history: list[ChatMessage] = field(default_factory=list)
    mcp_runtime: McpToolRuntimePort | None = None

    def send_user_message(self, text: str) -> ConversationResult:
        user_message = ChatMessage(role="user", content=text)
        self.history.append(user_message)

        if self.mcp_runtime is not None and hasattr(self.llm, "complete_raw"):
            return self._send_with_tools_loop()
        return self._send_plain()

    def _send_plain(self) -> ConversationResult:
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
        return self._finalize_assistant_raw(raw_response)

    def _send_with_tools_loop(self) -> ConversationResult:
        mcp_cfg = self.character.mcp
        if mcp_cfg is None:
            return self._send_plain()
        max_rounds = mcp_cfg.max_tool_rounds
        complete_raw = getattr(self.llm, "complete_raw")
        system_msg = ChatMessage(role="system", content=self.character.system_prompt)
        tools_payload = self.mcp_runtime.openai_tools_payload()
        tools: list[dict[str, Any]] | None = tools_payload if tools_payload else None

        msg: dict[str, Any] | None = None
        for _ in range(max_rounds):
            try:
                msg = complete_raw(
                    chat_messages_to_openai([system_msg, *self.history]),
                    tools,
                )
            except Exception as exc:
                return ConversationResult(
                    assistant_text="",
                    emotion=self.character.default_emotion,
                    error=f"LLM request failed: {exc}",
                )
            if msg.get("tool_calls"):
                self.history.append(chat_message_from_api_assistant(msg))
                for tc in msg["tool_calls"]:
                    fn = tc["function"]["name"]
                    raw_args = tc["function"].get("arguments") or "{}"
                    try:
                        args: dict[str, object] = (
                            json.loads(raw_args)
                            if isinstance(raw_args, str)
                            else dict(raw_args)
                        )
                    except (json.JSONDecodeError, TypeError, ValueError):
                        args = {}
                    try:
                        tool_text = self.mcp_runtime.call_tool(fn, args or {})
                    except Exception as exc:
                        tool_text = f"MCP tool execution failed: {exc}"
                    self.history.append(
                        ChatMessage(
                            role="tool",
                            content=tool_text,
                            tool_call_id=tc["id"],
                        )
                    )
                continue
            raw_response = assistant_text_from_api_message(msg)
            return self._finalize_assistant_raw(raw_response)

        detail = ""
        if msg and msg.get("tool_calls"):
            detail = " (model still requested tools)"
        return ConversationResult(
            assistant_text="",
            emotion=self.character.default_emotion,
            error=f"MCP tool round limit exceeded{detail}",
        )

    def _finalize_assistant_raw(self, raw_response: str) -> ConversationResult:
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
                portrait_sequence=parsed.portrait_sequence,
            )

        return ConversationResult(
            assistant_text=parsed.visible_text,
            emotion=parsed.emotion,
            audio=audio,
            portrait_sequence=parsed.portrait_sequence,
        )
