import json
from typing import Any

import httpx

from arcueid_pet.adapters.openai_compat_url import openai_chat_completions_url
from arcueid_pet.core.config import LLMConfig
from arcueid_pet.core.openai_message_format import chat_messages_to_openai
from arcueid_pet.core.ports import ChatMessage, LLMPort


class OpenAIChatAdapter(LLMPort):
    def __init__(self, config: LLMConfig, client: httpx.Client | None = None) -> None:
        self._config = config
        self._client = client or httpx.Client(timeout=config.timeout_seconds)

    def complete_raw(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None,
    ) -> dict[str, Any]:
        url = openai_chat_completions_url(self._config.base_url)
        body: dict[str, Any] = {
            "model": self._config.model,
            "messages": messages,
        }
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "auto"
        response = self._client.post(
            url,
            headers={"Authorization": f"Bearer {self._config.api_key}"},
            json=body,
        )
        response.raise_for_status()
        payload = response.json()
        return dict(payload["choices"][0]["message"])

    def complete(self, messages: list[ChatMessage]) -> str:
        msg = self.complete_raw(chat_messages_to_openai(messages), None)
        if msg.get("tool_calls"):
            raise RuntimeError(
                "LLM returned tool_calls but this request was sent without MCP tools enabled"
            )
        content = msg.get("content")
        if content is None:
            return ""
        if isinstance(content, str):
            return content
        return json.dumps(content)
