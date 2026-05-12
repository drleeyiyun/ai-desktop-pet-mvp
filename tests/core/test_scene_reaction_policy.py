import time

from arcueid_pet.core.scene_reaction_policy import SceneReactionPolicy, TriggerDecision


def test_cooldown_blocks_second_fire() -> None:
    pol = SceneReactionPolicy(min_seconds_between_auto_replies=10.0, max_auto_replies_per_hour=99)
    now = 1000.0
    assert pol.evaluate("hello screen", now=now).should_fire is True
    assert pol.evaluate("different", now=now + 1.0).should_fire is False


def test_similar_digest_skipped_when_enabled() -> None:
    pol = SceneReactionPolicy(
        min_seconds_between_auto_replies=0.0,
        max_auto_replies_per_hour=99,
        similarity_skip_threshold=0.95,
    )
    now = 0.0
    d = "gameplay stream with chat on the right"
    assert pol.evaluate(d, now=now).should_fire is True
    assert pol.evaluate(d + " ", now=now + 100.0).should_fire is False


def test_hourly_cap() -> None:
    pol = SceneReactionPolicy(min_seconds_between_auto_replies=0.0, max_auto_replies_per_hour=2)
    t = 0.0
    assert pol.evaluate("a", now=t).should_fire is True
    assert pol.evaluate("b", now=t + 1).should_fire is True
    assert pol.evaluate("c", now=t + 2).should_fire is False
