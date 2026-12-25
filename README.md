<h1 align="center">HookForge</h1>

<p align="center"><strong>Webhook routing by customer and event type</strong></p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white">
  <img alt="Storage today: JSON" src="https://img.shields.io/badge/storage-JSON-334155?style=flat-square">
  <img alt="PostgreSQL schema available" src="https://img.shields.io/badge/PostgreSQL-schema_ready-4169E1?style=flat-square&logo=postgresql&logoColor=white">
</p>

Register a URL for `store-42` and `invoice.paid`. When that store publishes a paid invoice, HookForge returns the matching URL. A different store's invoice won't match.

**Current status** — The API saves registrations and events to JSON. PostgreSQL persistence and outbound webhook delivery are still in development.

## Run locally

From the project root, with [dependencies](requirements.txt) installed, run `python -m uvicorn app.main:app --reload`. Explore the API at [localhost:8000/docs](http://127.0.0.1:8000/docs).

| Route | Result |
| --- | --- |
| `GET /healthz` | `200` · API health |
| `POST /v1/endpoints` | `201` · Register a URL and its subscriptions in `app/consumers.json` |
| `POST /v1/events` | `200` · Save the event in `app/events.json` and return its ID and matching destinations |

## Test routing

In a second PowerShell terminal, register the endpoint and choose **`3`** (`invoice.paid`) when prompted. The [CLI](tools/fake_producer.py) requires a token. The API doesn't validate it yet.

```powershell
$env:HOOKFORGE_API_KEY = 'local-demo'
python tools/fake_producer.py register store-42 https://example.com/hooks/billing

$payload = New-TemporaryFile
'{"invoice_id":"inv_1042","amount":2500}' | Set-Content $payload.FullName -Encoding ascii
python tools/fake_producer.py send store-42 invoice.paid evt-001 $payload.FullName
```

The returned `destinations` should include the endpoint ID from registration. Change `store-42` to an unsubscribed customer to get an empty list. Reusing `evt-001` creates another event.

## PostgreSQL schema

Use **one** command below to load [schema.sql](schema/schema.sql) into an existing empty `hookforge` database and list the six tables. Replace the example role and container name with yours. Skip this step if the schema is already loaded.

**Docker** · PowerShell

```powershell
Get-Content -Raw .\schema\schema.sql | docker exec -i hookforge-pg psql -U hookforge_app -d hookforge -v ON_ERROR_STOP=1 -1 -f - -c '\dt'
```

**Local PostgreSQL** · PowerShell

```powershell
psql -h 127.0.0.1 -p 5432 -U hookforge_app -d hookforge -v ON_ERROR_STOP=1 -1 -f .\schema\schema.sql -c '\dt'
```

The planned worker will use PostgreSQL as its queue. Each event and its pending deliveries will commit together. A failed delivery can then retry independently without resending to successful endpoints.
