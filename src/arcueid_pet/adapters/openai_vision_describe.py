from __future__ import annotations

import base64

import httpx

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
        url = self._llm.base_url.rstrip("/") + "/chat/completions"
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
        response.raise_for_status()
        payload = response.json()
        text = str(payload["choices"][0]["message"]["content"]).strip()
        max_chars = self._vision.digest_max_chars
        if len(text) > max_chars:
            return text[:max_chars]
        return text
