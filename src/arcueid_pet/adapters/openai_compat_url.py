"""Helpers for OpenAI-compatible HTTP endpoints."""

_CHAT = "/chat/completions"


def openai_chat_completions_url(base_url: str) -> str:
    """POST URL for ``…/chat/completions``.

    Accepts either an API root (e.g. ``https://api.example.com/v1`` or
    ``https://api.deepseek.com``) or a URL that already ends with
    ``/chat/completions`` (some users paste the full endpoint from docs).
    """
    b = (base_url or "").strip().rstrip("/")
    if b.lower().endswith(_CHAT):
        return b
    return f"{b}{_CHAT}"
