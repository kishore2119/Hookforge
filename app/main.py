import json
from pathlib import Path
from threading import Lock
from uuid import uuid4

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()
EVENTS_FILE = Path("events.json")
events_lock = Lock()

class IncomingEvent(BaseModel):
    customer_ref : str = Field(min_length=1)
    event_type : str = Field(min_length=1)
    event_key : str = Field(min_length=1)
    payload : dict


@app.get("/healthz")
def health_check():
    return {"status" : "ok"}

@app.post("/v1/events")
def receive_event(event : IncomingEvent):
    event_id = str(uuid4())
    record = {
        "id" : event_id,
        **event.model_dump()
    }
    with events_lock:
        try:
            events = json.loads(EVENTS_FILE.read_text(encoding="utf-8"))
        except FileNotFoundError:
            events = []

        events.append(record)
        temp_file = EVENTS_FILE.with_suffix(".json.tmp")
        temp_file.write_text(json.dumps(events, indent=2), encoding="utf-8")
        temp_file.replace(EVENTS_FILE)

    return {"id" : event_id}