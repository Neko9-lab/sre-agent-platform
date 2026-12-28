from datetime import datetime
from uuid import uuid4

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="SRE Agent Platform")


class EventCreateRequest(BaseModel):
    device_id: str = Field(min_length=1)
    event_type: str = Field(min_length=1)
    alert_time: datetime
    trace_id: str | None = None
    description: str | None = None
    firmware_version: str | None = None
    error_code: str | None = None


class EventCreateResponse(BaseModel):
    event_id: str
    trace_id: str
    status: str


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/events", response_model=EventCreateResponse)
def create_event(payload: EventCreateRequest):
    trace_id = payload.trace_id or f"trc_{uuid4().hex[:12]}"
    resp = EventCreateResponse(
        event_id=f"evt_{uuid4().hex[:12]}", trace_id=trace_id, status="accepted"
    )
    return resp
