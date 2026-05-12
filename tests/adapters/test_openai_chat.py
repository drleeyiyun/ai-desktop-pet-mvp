import json

import httpx

from arcueid_pet.adapters.openai_chat import OpenAIChatAdapter
from arcueid_pet.core.config import LLMConfig
from arcueid_pet.core.ports import ChatMessage


def test_posts_openai_compatible_chat_request() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": "[emotion:happy] Hello."}},
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    adapter = OpenAIChatAdapter(
        LLMConfig(base_url="https://api.example.com/v1", api_key="test-key", model="test-model"),
        client=client,
    )

    result = adapter.complete([ChatMessage(role="user", content="Hi")])

    assert result == "[emotion:happy] Hello."
    assert requests[0].url == httpx.URL("https://api.example.com/v1/chat/completions")
    assert requests[0].headers["authorization"] == "Bearer test-key"
    body = json.loads(requests[0].content)
    assert body["model"] == "test-model"
    assert body["messages"] == [{"role": "user", "content": "Hi"}]
