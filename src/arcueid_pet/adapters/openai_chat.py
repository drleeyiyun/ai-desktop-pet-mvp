import httpx

from arcueid_pet.adapters.openai_compat_url import openai_chat_completions_url
from arcueid_pet.core.config import LLMConfig
from arcueid_pet.core.ports import ChatMessage, LLMPort


class OpenAIChatAdapter(LLMPort):
    def __init__(self, config: LLMConfig, client: httpx.Client | None = None) -> None:
        self._config = config
        self._client = client or httpx.Client(timeout=config.timeout_seconds)

    def complete(self, messages: list[ChatMessage]) -> str:
        url = openai_chat_completions_url(self._config.base_url)
        response = self._client.post(
            url,
            headers={"Authorization": f"Bearer {self._config.api_key}"},
            json={
                "model": self._config.model,
                "messages": [{"role": message.role, "content": message.content} for message in messages],
            },
        )
        response.raise_for_status()
        payload = response.json()
        return str(payload["choices"][0]["message"]["content"])
