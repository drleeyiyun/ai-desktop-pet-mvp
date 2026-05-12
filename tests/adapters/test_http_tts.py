import json

import httpx

from arcueid_pet.adapters.http_tts import HttpTTSAdapter
from arcueid_pet.core.config import TTSConfig


def test_posts_tts_request_and_returns_audio_bytes() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, content=b"wav-bytes", headers={"content-type": "audio/wav"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    adapter = HttpTTSAdapter(
        TTSConfig(endpoint="http://127.0.0.1:9880/tts", voice="nanami", format="wav"),
        client=client,
    )

    result = adapter.synthesize("Hello.")

    assert result == b"wav-bytes"
    assert requests[0].url == httpx.URL("http://127.0.0.1:9880/tts")
    body = json.loads(requests[0].content)
    assert body == {"text": "Hello.", "voice": "nanami", "format": "wav"}
