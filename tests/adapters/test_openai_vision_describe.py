import json

import httpx
import pytest

from arcueid_pet.adapters.openai_vision_describe import OpenAIVisionDescribeAdapter
from arcueid_pet.core.config import LLMConfig, VisionConfig


def test_posts_multimodal_chat_completion() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        body = json.loads(request.content)
        assert body["model"] == "gpt-4o-mini"
        assert body["messages"][0] == {
            "role": "system",
            "content": "Describe the screen briefly.",
        }
        user = body["messages"][-1]
        assert user["role"] == "user"
        assert isinstance(user["content"], list)
        assert user["content"][0]["type"] == "text"
        assert user["content"][0]["text"] == "What do you see?"
        assert user["content"][1]["type"] == "image_url"
        url = user["content"][1]["image_url"]["url"]
        assert url.startswith("data:image/jpeg;base64,")
        return httpx.Response(200, json={"choices": [{"message": {"content": "Stream UI."}}]})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    llm = LLMConfig(base_url="https://api.example.com/v1", api_key="k", model="gpt-4o-mini")
    vision = VisionConfig(
        enabled=True,
        scene_system_prompt="Describe the screen briefly.",
        digest_max_chars=400,
    )
    ad = OpenAIVisionDescribeAdapter(llm, vision, client=client)
    out = ad.describe_screen(image_jpeg=b"\xff\xd8\xff", user_instruction="What do you see?")
    assert out == "Stream UI."
    assert requests[0].url == httpx.URL("https://api.example.com/v1/chat/completions")


def test_truncates_to_digest_max_chars() -> None:
    long_reply = "x" * 200

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": long_reply}}]})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    llm = LLMConfig(base_url="https://api.example.com/v1", api_key="k", model="m")
    vision = VisionConfig(enabled=True, digest_max_chars=80)
    ad = OpenAIVisionDescribeAdapter(llm, vision, client=client)
    out = ad.describe_screen(image_jpeg=b"\xff\xd8\xff", user_instruction="?")
    assert out == "x" * 80


def test_http_error_surfaces_body_and_deepseek_hint() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": {"message": "image not supported"}})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    llm = LLMConfig(
        base_url="https://api.deepseek.com",
        api_key="k",
        model="deepseek-v4-flash",
    )
    vision = VisionConfig(enabled=True)
    ad = OpenAIVisionDescribeAdapter(llm, vision, client=client)
    with pytest.raises(RuntimeError, match="400") as exc:
        ad.describe_screen(image_jpeg=b"\xff\xd8\xff", user_instruction="?")
    msg = str(exc.value)
    assert "DeepSeek" in msg
    assert "text-only" in msg
    assert "image not supported" in msg


def test_http_error_without_deepseek_hint() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, text="bad request")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    llm = LLMConfig(
        base_url="https://api.openai.com/v1",
        api_key="k",
        model="gpt-4o-mini",
    )
    vision = VisionConfig(enabled=True)
    ad = OpenAIVisionDescribeAdapter(llm, vision, client=client)
    with pytest.raises(RuntimeError, match="400") as exc:
        ad.describe_screen(image_jpeg=b"\xff\xd8\xff", user_instruction="?")
    assert "DeepSeek" not in str(exc.value)
