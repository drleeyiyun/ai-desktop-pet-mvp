import json
from unittest.mock import MagicMock, patch

import httpx

from arcueid_pet.adapters.gptsovits_api_v2_tts import GptSoVitsApiV2TTSAdapter
from arcueid_pet.core.config import GptSoVitsApiV2Params, TTSConfig


def test_posts_tts_json_and_returns_audio_bytes() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, content=b"wav-bytes", headers={"content-type": "audio/wav"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    params = GptSoVitsApiV2Params(
        ref_audio_path="C:/ref/ref.wav",
        prompt_lang="ja",
        text_lang="ja",
        prompt_text="参考です。",
    )
    adapter = GptSoVitsApiV2TTSAdapter(
        TTSConfig(
            provider="gptsovits_api_v2",
            endpoint="http://127.0.0.1:9872",
            format="wav",
            gptsovits_api_v2=params,
        ),
        client=client,
    )

    result = adapter.synthesize("合成したい文。")

    assert result == b"wav-bytes"
    assert len(requests) == 1
    assert requests[0].url == httpx.URL("http://127.0.0.1:9872/tts")
    body = json.loads(requests[0].content)
    assert body == {
        "text": "合成したい文。",
        "text_lang": "ja",
        "ref_audio_path": "C:/ref/ref.wav",
        "prompt_text": "参考です。",
        "prompt_lang": "ja",
        "text_split_method": "cut5",
        "streaming_mode": False,
        "media_type": "wav",
    }


def test_accepts_full_tts_url_without_duplicating_path() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, content=b"x")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    adapter = GptSoVitsApiV2TTSAdapter(
        TTSConfig(
            provider="gptsovits_api_v2",
            endpoint="http://127.0.0.1:9872/tts",
            format="wav",
            gptsovits_api_v2=GptSoVitsApiV2Params(
                ref_audio_path="r.wav",
                prompt_lang="ja",
                text_lang="ja",
            ),
        ),
        client=client,
    )
    adapter.synthesize("a")
    assert requests[0].url == httpx.URL("http://127.0.0.1:9872/tts")


def test_calls_set_weight_endpoints_on_init_when_configured() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.path == "/set_gpt_weights":
            assert request.url.params["weights_path"] == "C:/gpt/a.ckpt"
            return httpx.Response(200, json={"message": "success"})
        if request.url.path == "/set_sovits_weights":
            assert request.url.params["weights_path"] == "C:/sov/b.pth"
            return httpx.Response(200, json={"message": "success"})
        if request.url.path == "/tts":
            return httpx.Response(200, content=b"wav")
        raise AssertionError(f"unexpected {request.url}")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    adapter = GptSoVitsApiV2TTSAdapter(
        TTSConfig(
            provider="gptsovits_api_v2",
            endpoint="http://127.0.0.1:9872",
            format="wav",
            gptsovits_api_v2=GptSoVitsApiV2Params(
                ref_audio_path="r.wav",
                prompt_lang="ja",
                text_lang="ja",
                gpt_weights_path="C:/gpt/a.ckpt",
                sovits_weights_path="C:/sov/b.pth",
            ),
        ),
        client=client,
    )

    assert [request.url.path for request in requests] == ["/set_gpt_weights", "/set_sovits_weights"]
    adapter.synthesize("x")
    assert [request.url.path for request in requests] == [
        "/set_gpt_weights",
        "/set_sovits_weights",
        "/tts",
    ]


def test_weight_calls_use_api_base_when_endpoint_is_full_tts_url() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.path == "/set_gpt_weights":
            return httpx.Response(200, json={"message": "success"})
        if request.url.path == "/tts":
            return httpx.Response(200, content=b"x")
        raise AssertionError(request.url)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    GptSoVitsApiV2TTSAdapter(
        TTSConfig(
            provider="gptsovits_api_v2",
            endpoint="http://127.0.0.1:9872/tts",
            format="wav",
            gptsovits_api_v2=GptSoVitsApiV2Params(
                ref_audio_path="r.wav",
                prompt_lang="ja",
                text_lang="ja",
                gpt_weights_path="C:/w.ckpt",
            ),
        ),
        client=client,
    )
    assert requests[0].url == httpx.URL("http://127.0.0.1:9872/set_gpt_weights?weights_path=C%3A%2Fw.ckpt")


def test_legacy_calls_set_model_and_posts_root() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.path == "/set_model":
            assert request.url.params["gpt_model_path"] == "C:/g.ckpt"
            assert request.url.params["sovits_model_path"] == "C:/s.pth"
            return httpx.Response(200, json={"code": 0, "message": "Success"})
        if request.url.path == "/":
            body = json.loads(request.content)
            assert body["text_language"] == "all_ja"
            assert body["prompt_language"] == "all_ja"
            assert body["refer_wav_path"] == "C:/ref.wav"
            assert body["text"] == "やあ"
            return httpx.Response(200, content=b"wav")
        raise AssertionError(request.url)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    adapter = GptSoVitsApiV2TTSAdapter(
        TTSConfig(
            provider="gptsovits_api_v2",
            endpoint="http://127.0.0.1:9872",
            format="wav",
            gptsovits_api_v2=GptSoVitsApiV2Params(
                server_api="api_legacy",
                ref_audio_path="C:/ref.wav",
                prompt_lang="ja",
                text_lang="ja",
                prompt_text="参考",
                gpt_weights_path="C:/g.ckpt",
                sovits_weights_path="C:/s.pth",
            ),
        ),
        client=client,
    )

    assert [r.url.path for r in requests] == ["/set_model"]
    out = adapter.synthesize("やあ")
    assert out == b"wav"
    assert [r.url.path for r in requests] == ["/set_model", "/"]


@patch("arcueid_pet.adapters.gptsovits_api_v2_tts.Client")
def test_gradio_predict_reads_output_file(mock_client_cls: MagicMock, tmp_path) -> None:
    out = tmp_path / "speech.wav"
    out.write_bytes(b"gradio-wav")

    mock_inst = MagicMock()
    mock_inst.predict.return_value = str(out)
    mock_client_cls.return_value = mock_inst

    adapter = GptSoVitsApiV2TTSAdapter(
        TTSConfig(
            provider="gptsovits_api_v2",
            endpoint="http://127.0.0.1:9872",
            format="wav",
            gptsovits_api_v2=GptSoVitsApiV2Params(
                server_api="gradio_http",
                ref_audio_path="C:/ref.wav",
                prompt_lang="ja",
                text_lang="ja",
                prompt_text="参考",
            ),
        ),
    )

    assert mock_inst.predict.call_count == 0
    audio = adapter.synthesize("こんにちは")
    assert audio == b"gradio-wav"
    assert mock_inst.predict.call_count == 1
    _args, kwargs = mock_inst.predict.call_args
    assert kwargs["api_name"] == "/get_tts_wav"
    assert _args[0]["path"] == "C:/ref.wav"
    assert _args[2] == "日文"
    assert _args[3] == "こんにちは"
    assert _args[4] == "日文"


@patch("arcueid_pet.adapters.gptsovits_api_v2_tts.Client")
def test_gradio_calls_change_weights_when_dropdown_choices_set(mock_client_cls: MagicMock) -> None:
    mock_inst = MagicMock()
    mock_inst.predict.return_value = ()
    mock_client_cls.return_value = mock_inst

    GptSoVitsApiV2TTSAdapter(
        TTSConfig(
            provider="gptsovits_api_v2",
            endpoint="http://127.0.0.1:9872",
            format="wav",
            gptsovits_api_v2=GptSoVitsApiV2Params(
                server_api="gradio_http",
                ref_audio_path="C:/ref.wav",
                prompt_lang="ja",
                text_lang="ja",
                gradio_gpt_choice="不训练直接推v2底模！",
                gradio_sovits_choice="不训练直接推v2Pro底模！",
            ),
        ),
    )

    names = [c.kwargs.get("api_name") for c in mock_inst.predict.call_args_list]
    assert names == ["/change_gpt_weights", "/change_sovits_weights"]
