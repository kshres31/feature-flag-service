from sdk.flagclient import FlagClient


class FakeClient(FlagClient):
    def __init__(self, responses, **kw):
        super().__init__("http://flags.local", **kw)
        self.responses = responses
        self.calls = 0

    def _fetch(self, user):
        self.calls += 1
        result = self.responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def test_caches_within_ttl():
    c = FakeClient([{"a": True}])
    assert c.is_enabled("a", {"id": "u1"})
    assert c.is_enabled("a", {"id": "u1"})
    assert c.calls == 1


def test_refetches_after_ttl():
    c = FakeClient([{"a": True}, {"a": False}], ttl=0)
    assert c.is_enabled("a", {"id": "u1"}) is True
    assert c.is_enabled("a", {"id": "u1"}) is False


def test_serves_stale_when_service_down():
    c = FakeClient([{"a": True}, ConnectionError()], ttl=0)
    c.is_enabled("a", {"id": "u1"})
    assert c.is_enabled("a", {"id": "u1"}) is True


def test_default_when_never_reached():
    c = FakeClient([ConnectionError()])
    assert c.is_enabled("a", {"id": "u1"}, default=True) is True
