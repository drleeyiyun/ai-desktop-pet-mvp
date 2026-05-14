"""Serialize ``ChatMessage`` history to OpenAI Chat Completions ``messages`` JSON."""

from __future__ import annotations

import json
from typing import Any

from arcueid_pet.core.ports import ChatMessage


def chat_messages_to_openai(messages: list[ChatMessage]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for m in messages:
        if m.role == "tool":
            if not m.tool_call_id:
                raise ValueError("ChatMessage with role=tool requires tool_call_id")
            out.append(
                {
                    "role": "tool",
                    "tool_call_id": m.tool_call_id,
                    "content": m.content,
                }
            )
        elif m.tool_calls:
            row: dict[str, Any] = {
                "role": "assistant",
                "tool_calls": [dict(tc) for tc in m.tool_calls],
            }
            row["content"] = m.content if m.content else None
            out.append(row)
        else:
            out.append({"role": m.role, "content": m.content})
    return out


def assistant_text_from_api_message(msg: dict[str, Any]) -> str:
    content = msg.get("content")
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    return json.dumps(content)


def chat_message_from_api_assistant(msg: dict[str, Any]) -> ChatMessage:
    raw_tc = msg.get("tool_calls")
    tc_tuple: tuple[dict, ...] | None = None
    if raw_tc:
        tc_tuple = tuple(dict(x) for x in raw_tc)
    text = assistant_text_from_api_message(msg)
    return ChatMessage(role="assistant", content=text, tool_calls=tc_tuple)
