def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_create_and_get_flag(client):
    res = client.post("/flags", json={"key": "new-checkout", "description": "v2 checkout"})
    assert res.status_code == 201
    assert res.json()["enabled"] is False

    res = client.get("/flags/new-checkout")
    assert res.json()["description"] == "v2 checkout"


def test_duplicate_key_is_409(client):
    client.post("/flags", json={"key": "dup"})
    assert client.post("/flags", json={"key": "dup"}).status_code == 409


def test_bad_key_rejected(client):
    assert client.post("/flags", json={"key": "Has Spaces"}).status_code == 422


def test_update_flag(client):
    client.post("/flags", json={"key": "beta"})
    res = client.patch("/flags/beta", json={"enabled": True, "rollout": 25})
    assert res.json()["enabled"] is True
    assert res.json()["rollout"] == 25


def test_rollout_out_of_range(client):
    client.post("/flags", json={"key": "beta"})
    assert client.patch("/flags/beta", json={"rollout": 150}).status_code == 422


def test_delete_flag(client):
    client.post("/flags", json={"key": "old"})
    assert client.delete("/flags/old").status_code == 204
    assert client.get("/flags/old").status_code == 404


def test_evaluate_endpoint(client):
    client.post("/flags", json={"key": "on", "enabled": True, "rollout": 100})
    client.post("/flags", json={"key": "off", "enabled": False, "rollout": 100})
    res = client.post("/evaluate", json={"user": {"id": "u1"}})
    assert res.json() == {"on": True, "off": False}


def test_rules_round_trip(client):
    rules = [{"attribute": "plan", "values": ["pro"]}]
    client.post("/flags", json={"key": "pro-only", "enabled": True, "rules": rules})
    assert client.get("/flags/pro-only").json()["rules"] == rules
    assert client.post("/evaluate", json={"user": {"plan": "pro"}}).json() == {"pro-only": True}


def test_writes_need_api_key(anon):
    assert anon.post("/flags", json={"key": "x"}).status_code == 401
    assert anon.post("/flags", json={"key": "x"}, headers={"X-API-Key": "nope"}).status_code == 401


def test_reads_dont_need_api_key(client, anon):
    client.post("/flags", json={"key": "x"})
    assert anon.get("/flags/x").status_code == 200
    assert anon.post("/evaluate", json={"user": {}}).status_code == 200
