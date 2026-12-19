from dataclasses import dataclass
from typing import Any, Callable

from infrai_client import InfraiClient


@dataclass(frozen=True)
class ShipmentEvent:
    shipment_id: str
    status: str
    occurred_at: str


@dataclass(frozen=True)
class ProofOfDelivery:
    shipment_id: str
    file_name: str
    checksum: str


def process_event(event: ShipmentEvent, proof: ProofOfDelivery, client: InfraiClient, persist: Callable[[dict], Any]) -> dict:
    """Persist a delivery event; capture a domain-shaped exception and re-raise it."""
    try:
        if event.shipment_id != proof.shipment_id:
            raise ValueError("proof of delivery belongs to another shipment")
        record = {"shipment_id": event.shipment_id, "status": event.status, "occurred_at": event.occurred_at, "pod_file": proof.file_name, "checksum": proof.checksum}
        persist(record)
        return record
    except Exception as exc:
        client.capture({
            "title": "shipment event processing failed",
            "message": str(exc),
            "level": "error",
            "fingerprint": [event.shipment_id, event.status],
            "exception": f"{type(exc).__name__}: {exc}",
            "context": {"shipment_id": event.shipment_id, "status": event.status, "pod_file": proof.file_name},
        })
        raise


def poll_worker(client: InfraiClient) -> dict:
    """The same Infrai key and base URL also power the worker that observes failures."""
    return client.consume(queue="shipments", max_messages=1, visibility_timeout=30)


if __name__ == "__main__":
    api = InfraiClient()
    event = ShipmentEvent("SHP-1042", "delivered", "2026-09-15T08:30:00Z")
    pod = ProofOfDelivery("SHP-1042", "pod-SHP-1042.jpg", "sha256:demo")
    print(process_event(event, pod, api, lambda record: print(record)))
    print(poll_worker(api))
