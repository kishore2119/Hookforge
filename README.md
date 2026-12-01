# HookForge

HookForge is a webhook delivery service for platforms that need to send events to other systems. A payments platform like Stripe could send payment and subscription updates. A developer platform like GitHub could send push and pull request events. An online store could use it to send order and shipping updates.

HookForge sends a signed copy of each event to every endpoint subscribed to that event type. If one endpoint is down, its delivery can be retried separately.

The project is at the design stage. The first version is planned around Python, FastAPI, and PostgreSQL.

## How it works

```mermaid
flowchart LR
    Producer -->|POST /v1/events| API[FastAPI]
    API -->|Save event and deliveries| DB[(PostgreSQL)]
    Worker[Delivery workers] <-->|Claim deliveries and record attempts| DB
    Worker -->|Signed POST| Receiver[Receiver endpoints]
```

The API saves the event and a delivery row for each matching endpoint in one transaction. It returns `202 Accepted` after that transaction commits. A producer that times out can send the same payload with the same `Idempotency-Key` and get back the original event if it was already saved. The producer is responsible for retrying events HookForge never received.

PostgreSQL also acts as the queue. Workers claim due deliveries with a short lease, sign each request with the endpoint's secret, and record the result. A `2xx` from the receiver marks the delivery as complete.

## When something fails

| What happens | How HookForge is designed to handle it |
| --- | --- |
| PostgreSQL is down when an event comes in. | Return `503` so the producer can retry with the same key. |
| The receiver is unreachable, times out, or returns `5xx`, `408`, or `429`. | Retry with exponential backoff and jitter. |
| A worker dies during a delivery. | Release the delivery for another worker when the lease expires, if attempts are still available. |
| A delivery fails permanently or runs out of retries. | Mark it as failed, keep its attempt history, and let an operator replay it. |

Delivery is at least once, and events can arrive out of order. If a receiver processes a webhook and the worker crashes before recording the result, the same event can arrive again. Receivers should check the timestamp, verify the HMAC signature, and deduplicate by event ID before processing the event.

The local design document covers the API and database schema. The build guide lays out the implementation and testing order.
