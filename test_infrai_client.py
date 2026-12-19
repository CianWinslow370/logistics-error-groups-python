from unittest.mock import Mock

import pytest

from infrai_client import InfraiClient, InfraiError


def response(status, envelope, headers=None):
    return Mock(status_code=status, headers=headers or {}, json=Mock(return_value=envelope))


@pytest.mark.parametrize("headers, delay", [({"Retry-After": "2.5"}, 2.5), ({}, 1)])
def test_rejected_429_retries(monkeypatch, headers, delay):
    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    request = Mock(side_effect=[
        response(429, {"ok": False, "error": {"code": "RATE_LIMITED"}}, headers),
        response(200, {"ok": True, "data": {"event_id": "test"}}),
    ])
    sleep = Mock()
    monkeypatch.setattr("infrai_client.requests.request", request)
    monkeypatch.setattr("infrai_client.time.sleep", sleep)

    assert InfraiClient().capture({"title": "test"}) == {"event_id": "test"}
    sleep.assert_called_once_with(delay)
    assert request.call_count == 2
    assert request.call_args_list[0].kwargs["headers"] == request.call_args_list[1].kwargs["headers"]


@pytest.mark.parametrize("status, calls, delays", [(429, 4, [1, 2, 4]), (400, 1, [])])
def test_rejection_is_surfaced(monkeypatch, status, calls, delays):
    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    request = Mock(return_value=response(status, {"ok": False, "error": {"code": "REJECTED"}}))
    sleep = Mock()
    monkeypatch.setattr("infrai_client.requests.request", request)
    monkeypatch.setattr("infrai_client.time.sleep", sleep)

    with pytest.raises(InfraiError) as error:
        InfraiClient().consume("shipments", 1, 30)
    assert error.value.status == status
    assert request.call_count == calls
    assert [call.args[0] for call in sleep.call_args_list] == delays
