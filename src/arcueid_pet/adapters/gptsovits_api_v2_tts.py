from __future__ import annotations

from pathlib import Path

import httpx
from gradio_client import Client

from arcueid_pet.core.config import GptSoVitsApiV2Params, TTSConfig
from arcueid_pet.core.ports import TTSPort


def _api_base_url(endpoint: str) -> str:
    base = endpoint.rstrip("/")
    if base.lower().endswith("/tts"):
        return base[: -len("/tts")].rstrip("/")
    return base


def _tts_post_url(endpoint: str) -> str:
    base = endpoint.rstrip("/")
    if base.lower().endswith("/tts"):
        return base
    return f"{base}/tts"


def _legacy_tts_post_url(endpoint: str) -> str:
    return f"{_api_base_url(endpoint)}/"


def _map_legacy_language(code: str) -> str:
    key = code.lower().strip()
    return {
        "ja": "all_ja",
        "zh": "all_zh",
        "cn": "all_zh",
        "ko": "all_ko",
        "en": "en",
        "yue": "all_yue",
    }.get(key, key)


def _map_gradio_ui_language(code: str) -> str:
    """Map short tags to GPT-SoVITS Gradio dropdown labels (中文 / 日文 / …)."""

    key = code.lower().strip()
    return {
        "ja": "日文",
        "zh": "中文",
        "cn": "中文",
        "en": "英文",
        "ko": "韩文",
        "yue": "粤语",
    }.get(key, code)


def _get_weights_ok_v2(response: httpx.Response, what: str) -> None:
    response.raise_for_status()
    if "application/json" in response.headers.get("content-type", "").lower():
        payload = response.json()
        if isinstance(payload, dict) and payload.get("message") != "success":
            raise RuntimeError(f"GPT-SoVITS {what} rejected: {payload}")


def _get_weights_ok_legacy_set_model(response: httpx.Response) -> None:
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or payload.get("code") != 0:
        raise RuntimeError(f"GPT-SoVITS set_model rejected: {payload}")


def _resolve_ref_audio_path(raw: str) -> str:
    """Absolute path for APIs/Gradio; relative paths are resolved from ``Path.cwd()``."""

    p = Path(raw)
    if p.is_absolute():
        return p.resolve().as_posix()
    return (Path.cwd() / p).resolve().as_posix()


class GptSoVitsApiV2TTSAdapter(TTSPort):
    """GPT-SoVITS: ``api_v2`` HTTP, legacy ``api.py`` HTTP, or local Gradio WebUI via ``gradio_client``."""

    def __init__(self, config: TTSConfig, client: httpx.Client | None = None) -> None:
        if config.provider != "gptsovits_api_v2" or config.gptsovits_api_v2 is None:
            raise ValueError("GptSoVitsApiV2TTSAdapter requires TTSConfig(provider=gptsovits_api_v2, ...)")
        self._config = config
        self._params: GptSoVitsApiV2Params = config.gptsovits_api_v2
        self._httpx: httpx.Client | None = None
        self._gradio: Client | None = None

        if self._params.server_api == "gradio_http":
            src = _api_base_url(config.endpoint)
            self._gradio = Client(
                src,
                verbose=False,
                httpx_kwargs={"timeout": config.timeout_seconds},
            )
            self._apply_gradio_weights_if_configured()
        else:
            self._httpx = client or httpx.Client(timeout=config.timeout_seconds)
            self._apply_remote_weights_if_configured()

    def _ref_audio_path_resolved(self) -> str:
        return _resolve_ref_audio_path(self._params.ref_audio_path)

    def _apply_gradio_weights_if_configured(self) -> None:
        assert self._gradio is not None
        p = self._params
        if not p.gradio_gpt_choice or not p.gradio_sovits_choice:
            return
        self._gradio.predict(p.gradio_gpt_choice, api_name="/change_gpt_weights")
        self._gradio.predict(
            p.gradio_sovits_choice,
            _map_gradio_ui_language(p.prompt_lang),
            _map_gradio_ui_language(p.text_lang),
            api_name="/change_sovits_weights",
        )

    def _apply_remote_weights_if_configured(self) -> None:
        assert self._httpx is not None
        base = _api_base_url(self._config.endpoint)
        p = self._params
        if p.server_api == "api_legacy":
            if p.gpt_weights_path and p.sovits_weights_path:
                r = self._httpx.get(
                    f"{base}/set_model",
                    params={
                        "gpt_model_path": p.gpt_weights_path,
                        "sovits_model_path": p.sovits_weights_path,
                    },
                )
                _get_weights_ok_legacy_set_model(r)
            return

        if p.gpt_weights_path:
            r = self._httpx.get(
                f"{base}/set_gpt_weights",
                params={"weights_path": p.gpt_weights_path},
            )
            _get_weights_ok_v2(r, "set_gpt_weights")
        if p.sovits_weights_path:
            r = self._httpx.get(
                f"{base}/set_sovits_weights",
                params={"weights_path": p.sovits_weights_path},
            )
            _get_weights_ok_v2(r, "set_sovits_weights")

    def _synthesize_gradio(self, text: str) -> bytes:
        assert self._gradio is not None
        p = self._params
        ref_payload: dict[str, object] = {
            "path": self._ref_audio_path_resolved(),
            "meta": {"_type": "gradio.FileData"},
        }
        pl = _map_gradio_ui_language(p.prompt_lang)
        tl = _map_gradio_ui_language(p.text_lang)
        result = self._gradio.predict(
            ref_payload,
            p.prompt_text,
            pl,
            text,
            tl,
            p.gradio_how_to_cut,
            15,
            1.0,
            1.0,
            False,
            1.0,
            False,
            None,
            p.gradio_sample_steps,
            False,
            0.3,
            api_name="/get_tts_wav",
        )
        if isinstance(result, str):
            return Path(result).read_bytes()
        raise TypeError(f"Unexpected Gradio return type: {type(result)!r}")

    def synthesize(self, text: str) -> bytes:
        if self._params.server_api == "gradio_http":
            return self._synthesize_gradio(text)

        assert self._httpx is not None
        if self._params.server_api == "api_legacy":
            body: dict[str, object] = {
                "refer_wav_path": self._ref_audio_path_resolved(),
                "prompt_text": self._params.prompt_text,
                "prompt_language": _map_legacy_language(self._params.prompt_lang),
                "text": text,
                "text_language": _map_legacy_language(self._params.text_lang),
                "top_k": 15,
                "top_p": 1.0,
                "temperature": 1.0,
                "speed": 1.0,
                "inp_refs": [],
                "sample_steps": 32,
                "if_sr": False,
            }
            response = self._httpx.post(_legacy_tts_post_url(self._config.endpoint), json=body)
            response.raise_for_status()
            return response.content

        payload = self._params.to_request_body(text, media_type=self._config.format)
        payload["ref_audio_path"] = self._ref_audio_path_resolved()
        response = self._httpx.post(_tts_post_url(self._config.endpoint), json=payload)
        response.raise_for_status()
        return response.content
