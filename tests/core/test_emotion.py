from arcueid_pet.core.emotion import parse_emotion


def test_strict_long_form_still_works() -> None:
    supported = {"neutral", "happy"}
    r = parse_emotion("[emotion:happy] Hello", supported, "neutral")
    assert r.emotion == "happy"
    assert r.visible_text == "Hello"
    assert r.portrait_sequence == ("happy",)


def test_long_form_space_after_colon() -> None:
    supported = {"neutral", "have_no_choice"}
    r = parse_emotion("[emotion: have_no_choice] ね", supported, "neutral")
    assert r.emotion == "have_no_choice"
    assert r.visible_text == "ね"
    assert r.portrait_sequence == ("have_no_choice",)


def test_long_form_case_insensitive_emotion_keyword() -> None:
    supported = {"happy", "sad"}
    r = parse_emotion("[EMOTION:happy] x", supported, "neutral")
    assert r.emotion == "happy"
    assert r.visible_text == "x"


def test_short_bracket_form_when_supported() -> None:
    supported = {"sad", "serious", "happy", "stunned"}
    raw = (
        "[sad] え〜 [emotion: serious] でも [emotion: happy] ふふっ [stunned] うわ"
    )
    r = parse_emotion(raw, supported, "neutral")
    assert r.portrait_sequence == ("sad", "serious", "happy", "stunned")
    assert "[" not in r.visible_text
    assert "え〜" in r.visible_text


def test_unknown_short_form_not_stripped() -> None:
    supported = {"neutral", "happy"}
    r = parse_emotion("See [unknown_tag] here", supported, "neutral")
    assert r.emotion == "neutral"
    assert r.portrait_sequence == ()
    assert r.visible_text == "See [unknown_tag] here"


def test_unknown_long_form_maps_default_and_strips() -> None:
    supported = {"neutral", "happy"}
    r = parse_emotion("[emotion:angry] Hi", supported, "neutral")
    assert r.emotion == "neutral"
    assert r.visible_text == "Hi"


def test_short_emotion_word_not_in_supported_left_as_is() -> None:
    supported = {"happy"}
    r = parse_emotion("[emotion] bracket", supported, "neutral")
    assert r.visible_text == "[emotion] bracket"
    assert r.portrait_sequence == ()


def test_case_insensitive_emotion_key() -> None:
    supported = {"happy"}
    r = parse_emotion("[emotion:Happy] ok", supported, "neutral")
    assert r.emotion == "happy"
    assert r.visible_text == "ok"
