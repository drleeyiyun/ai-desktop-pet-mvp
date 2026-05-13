from __future__ import annotations

import base64

import httpx

from arcueid_pet.adapters.openai_compat_url import openai_chat_completions_url
from arcueid_pet.core.config import LLMConfig, VisionConfig
from arcueid_pet.core.ports import VisionDescribePort


class OpenAIVisionDescribeAdapter(VisionDescribePort):
    def __init__(
        self,
        llm: LLMConfig,
        vision: VisionConfig,
        client: httpx.Client | None = None,
    ) -> None:
        self._llm = llm
        self._vision = vision
        self._client = client or httpx.Client(timeout=llm.timeout_seconds)

    def describe_screen(self, *, image_jpeg: bytes, user_instruction: str) -> str:
        b64 = base64.standard_b64encode(image_jpeg).decode("ascii")
        data_uri = f"data:image/jpeg;base64,{b64}"
        url = openai_chat_completions_url(self._llm.base_url)
        response = self._client.post(
            url,
            headers={"Authorization": f"Bearer {self._llm.api_key}"},
            json={
                "model": self._llm.model,
                "messages": [
                    {"role": "system", "content": self._vision.scene_system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": user_instruction},
                            {"type": "image_url", "image_url": {"url": data_uri}},
                        ],
                    },
                ],
            },
        )
        if httpx.codes.is_error(response.status_code):
            snippet = (response.text or "").strip().replace("\r\n", "\n")
            if len(snippet) > 800:
                snippet = snippet[:800] + "…"
            detail = f" Body: {snippet}" if snippet else ""
            hint = ""
            if "deepseek" in self._llm.base_url.lower():
                hint = (
                    " DeepSeek's chat API for deepseek-v4-flash / deepseek-v4-pro is text-only; "
                    "screen vision needs a different OpenAI-compatible provider that accepts "
                    "`image_url` (e.g. OpenAI `gpt-4o-mini` / `gpt-4o`, or another multimodal endpoint)."
                )
            raise RuntimeError(
                f"Vision describe HTTP {response.status_code} for {response.url}.{detail}{hint}"
            )
        response.raise_for_status()
        payload = response.json()
        text = str(payload["choices"][0]["message"]["content"]).strip()
        max_chars = self._vision.digest_max_chars
        if len(text) > max_chars:
            return text[:max_chars]
        return text
