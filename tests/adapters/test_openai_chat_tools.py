import json

import httpx

from arcueid_pet.adapters.openai_chat import OpenAIChatAdapter
from arcueid_pet.core.config import LLMConfig


def test_complete_raw_with_tool_calls_then_text() -> None:
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        calls.append(body)
        if len(calls) == 1:
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": None,
                                "tool_calls": [
                                    {
                                        "id": "call_1",
                                        "type": "function",
                                        "function": {
                                            "name": "srv__echo",
                                            "arguments": '{"q": "hi"}',
                                        },
                                    }
                                ],
                            }
                        }
                    ]
                },
            )
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "[emotion:happy] Done.",
                        }
                    }
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    llm = LLMConfig(base_url="https://api.example.com/v1", api_key="k", model="m")
    ad = OpenAIChatAdapter(llm, client=client)
    tools = [
        {
            "type": "function",
            "function": {
                "name": "srv__echo",
                "description": "echo",
                "parameters": {"type": "object", "properties": {"q": {"type": "string"}}},
            },
        }
    ]
    msg1 = ad.complete_raw(
        [{"role": "user", "content": "Hello"}],
        tools,
    )
    assert msg1.get("tool_calls")
    msg2 = ad.complete_raw(
        [
            {"role": "user", "content": "Hello"},
            {
                "role": "assistant",
                "content": None,
                "tool_calls": msg1["tool_calls"],
            },
            {"role": "tool", "tool_call_id": "call_1", "content": "tool-out"},
        ],
        tools,
    )
    assert msg2.get("content") == "[emotion:happy] Done."
    assert "tools" in calls[0]
    assert calls[0]["tool_choice"] == "auto"
