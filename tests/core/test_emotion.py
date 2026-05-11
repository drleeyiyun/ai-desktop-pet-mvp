from arcueid_pet.core.emotion import parse_emotion


def test_extracts_supported_emotion_and_visible_text() -> None:
    result = parse_emotion("[emotion:happy] Hello there!", {"neutral", "happy"}, "neutral")

    assert result.emotion == "happy"
    assert result.visible_text == "Hello there!"
    assert result.raw_text == "[emotion:happy] Hello there!"


def test_falls_back_when_tag_is_missing() -> None:
    result = parse_emotion("Hello there!", {"neutral", "happy"}, "neutral")

    assert result.emotion == "neutral"
    assert result.visible_text == "Hello there!"


def test_does_not_parse_emotion_tag_in_middle_of_text() -> None:
    result = parse_emotion("Hello [emotion:happy] there!", {"neutral", "happy"}, "neutral")

    assert result.emotion == "neutral"
    assert result.visible_text == "Hello [emotion:happy] there!"


def test_falls_back_and_removes_unsupported_tag() -> None:
    result = parse_emotion("[emotion:angry] Hello there!", {"neutral", "happy"}, "neutral")

    assert result.emotion == "neutral"
    assert result.visible_text == "Hello there!"
