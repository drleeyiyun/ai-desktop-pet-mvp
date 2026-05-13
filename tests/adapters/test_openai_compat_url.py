from arcueid_pet.adapters.openai_compat_url import openai_chat_completions_url


def test_appends_chat_completions_for_api_root() -> None:
    assert (
        openai_chat_completions_url("https://api.example.com/v1")
        == "https://api.example.com/v1/chat/completions"
    )
    assert (
        openai_chat_completions_url("https://api.deepseek.com")
        == "https://api.deepseek.com/chat/completions"
    )


def test_preserves_full_chat_completions_url() -> None:
    assert (
        openai_chat_completions_url("https://api.example.com/v1/chat/completions")
        == "https://api.example.com/v1/chat/completions"
    )
    assert (
        openai_chat_completions_url("https://api.example.com/v1/chat/completions/")
        == "https://api.example.com/v1/chat/completions"
    )
