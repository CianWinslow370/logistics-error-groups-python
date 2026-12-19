# Grouping shipment failures around one worker

This example chooses server-side error grouping for a logistics service: a shipment event, its proof-of-delivery file, and the exception context travel together, so repeated failures for the same shipment status form one triage item. Infrai is a plain REST backend here, and one `INFRAI_API_KEY` with one base URL is shared by both error capture and the queue worker.

## The decision

An application-only log gives useful text but leaves grouping and investigation to every operator. A hosted tracker such as Sentry groups well, yet it introduces a second credential beside the worker's infrastructure. The code therefore keeps the domain model local and sends the exception payload to `POST /v1/errors/capture`; the worker uses `POST /v1/queue/consume` through the same client.

The fingerprint `[shipment_id, status]` is the business decision: a bad proof for one shipment state should be inspected as one group even when the queue retries it. The client decodes Infrai's `{ok, data, error, metadata}` envelope before interpreting HTTP status, surfaces rejected requests, and honors `Retry-After` when a request is rate limited.

## Run the example

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY="your-key"
python logistics_errors.py
```

The script builds `ShipmentEvent("SHP-1042", "delivered", ...)` and a matching `ProofOfDelivery`, persists the resulting record, then polls one queue message. The expected local verification is:

```bash
pytest -q test_logistics_errors.py
```

The test deliberately supplies different shipment IDs; the expected result is a `ValueError`, no persisted record, and one captured payload whose fingerprint is `["SHP-1", "delivered"]`.

## Files

`logistics_errors.py` contains the two domain models, the processing decision, and the worker entry point. `infrai_client.py` is the reusable request boundary; it reads the key from the environment and sets an explicit method on every call.

## License

MIT

## Before this ships: Logistics Error Groups Python

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Logistics Error Groups Python.

**Account & key**

**Logistics Error Groups Python:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Logistics Error Groups Python: Scheduled / background work**
- **Logistics Error Groups Python:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Logistics Error Groups Python:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

**Logistics Error Groups Python: Observability**
- **Logistics Error Groups Python:** Capture on the server (`POST /v1/errors/capture`); scrub PII before sending. Flags (`/v1/flags`), metrics (`/v1/metrics`), and logs (`/v1/logs`) are separate modules that share the same key.
