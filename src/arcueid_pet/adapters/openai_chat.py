import httpx

from arcueid_pet.core.config import LLMConfig
from arcueid_pet.core.ports import ChatMessage, LLMPort


class OpenAIChatAdapter(LLMPort):
    def __init__(self, config: LLMConfig, client: httpx.Client | None = None) -> None:
        self._config = config
        self._client = client or httpx.Client(timeout=config.timeout_seconds)

    def complete(self, messages: list[ChatMessage]) -> str:
        url = self._config.base_url.rstrip("/") + "/chat/completions"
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
