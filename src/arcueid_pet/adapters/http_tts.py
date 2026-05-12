import httpx

from arcueid_pet.core.config import TTSConfig
from arcueid_pet.core.ports import TTSPort


class HttpTTSAdapter(TTSPort):
    def __init__(self, config: TTSConfig, client: httpx.Client | None = None) -> None:
        self._config = config
        self._client = client or httpx.Client(timeout=config.timeout_seconds)

    def synthesize(self, text: str) -> bytes:
        response = self._client.post(
            self._config.endpoint,
            json={
                "text": text,
                "voice": self._config.voice or "",
                "format": self._config.format,
            },
        )
        response.raise_for_status()
        return response.content
