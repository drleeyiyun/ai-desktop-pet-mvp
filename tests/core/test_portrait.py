from pathlib import Path

from arcueid_pet.core.portrait import resolve_portrait_path


def test_resolves_requested_emotion() -> None:
    portraits = {
        "neutral": "assets/nanami/neutral.png",
        "happy": "assets/nanami/happy.png",
    }

    path = resolve_portrait_path("happy", "neutral", portraits, Path("/app"))

    assert path == Path("/app/assets/nanami/happy.png")


def test_falls_back_to_default_emotion() -> None:
    portraits = {
        "neutral": "assets/nanami/neutral.png",
    }

    path = resolve_portrait_path("sad", "neutral", portraits, Path("/app"))

    assert path == Path("/app/assets/nanami/neutral.png")
