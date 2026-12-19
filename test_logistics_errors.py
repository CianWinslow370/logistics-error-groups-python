import pytest

from logistics_errors import ProofOfDelivery, ShipmentEvent, process_event


class RecordingClient:
    def __init__(self):
        self.payloads = []

    def capture(self, payload):
        self.payloads.append(payload)
        return {"event_id": "evt-test"}


def test_mismatched_proof_is_captured_and_not_persisted():
    client = RecordingClient()
    persisted = []
    with pytest.raises(ValueError):
        process_event(ShipmentEvent("SHP-1", "delivered", "now"), ProofOfDelivery("SHP-2", "pod.jpg", "sha256:x"), client, persisted.append)
    assert persisted == []
    assert client.payloads[0]["fingerprint"] == ["SHP-1", "delivered"]
