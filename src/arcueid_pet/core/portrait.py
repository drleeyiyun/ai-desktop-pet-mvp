from pathlib import Path


def resolve_portrait_path(
    emotion: str,
    default_emotion: str,
    portraits: dict[str, str],
    project_root: Path,
) -> Path:
    portrait = portraits.get(emotion) or portraits[default_emotion]
    return project_root / portrait
