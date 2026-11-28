from app.evaluate import bucket, evaluate


def flag(**kw):
    return {"key": "f", "enabled": True, "rollout": 0, **kw}


def test_disabled_flag_is_off():
    assert evaluate(flag(enabled=False, rollout=100), {"id": "u1"}) is False


def test_full_rollout_is_on():
    assert evaluate(flag(rollout=100), {"id": "u1"}) is True


def test_bucket_is_stable():
    assert bucket("f", "u1") == bucket("f", "u1")


def test_rollout_roughly_matches_percentage():
    on = sum(evaluate(flag(rollout=30), {"id": f"user-{i}"}) for i in range(5000))
    assert 1300 < on < 1700


def test_rule_match_turns_flag_on():
    f = flag(rules=[{"attribute": "country", "values": ["NP", "US"]}])
    assert evaluate(f, {"id": "u1", "country": "NP"}) is True
    assert evaluate(f, {"id": "u1", "country": "CA"}) is False


def test_rules_ignored_when_disabled():
    f = flag(enabled=False, rules=[{"attribute": "id", "values": ["u1"]}])
    assert evaluate(f, {"id": "u1"}) is False


def test_missing_attribute_doesnt_match_none_string():
    f = flag(rules=[{"attribute": "plan", "values": ["None"]}])
    assert evaluate(f, {"id": "u1"}) is False
