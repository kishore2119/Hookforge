import json
from pathlib import Path
from threading import Lock
from uuid import uuid4

from fastapi import FastAPI
from pydantic import BaseModel, Field, HttpUrl

from app.db.connection import lifespan,get_pool

app = FastAPI(lifespan=lifespan)

APP_DIR = Path(__file__).resolve().parent
CONSUMERS_FILE = APP_DIR / "consumers.json"
EVENTS_FILE = APP_DIR / "events.json"

storage_lock = Lock()


class ConsumerRegistration(BaseModel):
    customer_ref: str = Field(min_length=1)
    url: HttpUrl
    event_types: list[str] = Field(min_length=1)


class IncomingEvent(BaseModel):
    customer_ref: str = Field(min_length=1)
    event_type: str = Field(min_length=1)
    event_key: str = Field(min_length=1)
    payload: dict


def read_records(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []


def write_records(path: Path, records: list):
    temporary_file = path.with_suffix(".json.tmp")
    temporary_file.write_text(
        json.dumps(records, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    temporary_file.replace(path)


@app.get("/healthz")
def health_check():
    return {"status": "ok"}


@app.post("/v1/endpoints", status_code=201)
def register_consumer(registration: ConsumerRegistration):
    record = {
        "id": str(uuid4()),
        **registration.model_dump(mode="json"),
    }

    with storage_lock:
        consumers = read_records(CONSUMERS_FILE)
        consumers.append(record)
        write_records(CONSUMERS_FILE, consumers)

    return record


@app.post("/v1/events")
def receive_event(event: IncomingEvent):
    event_id = str(uuid4())

    with storage_lock:
        consumers = read_records(CONSUMERS_FILE)

        destinations = [
            {"endpoint_id": consumer["id"], "url": consumer["url"]}
            for consumer in consumers
            if consumer["customer_ref"] == event.customer_ref
            and event.event_type in consumer["event_types"]
        ]

        record = {
            "id": event_id,
            **event.model_dump(),
            "destinations": destinations,
        }

        events = read_records(EVENTS_FILE)
        events.append(record)
        write_records(EVENTS_FILE, events)

    return {"id": event_id, "destinations": destinations}