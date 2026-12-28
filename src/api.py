from datetime import datetime
from uuid import uuid4

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="SRE Agent Platform")


class EventCreateRequest(BaseModel):
    device_id: str = Field(min_length=1)
    event_type: str
    alert_time: datetime
    trace_id: str | None = None
    description: str | None = None
    firmware_version: str | None = None
    error_code: str | None = None

    # TODO: 补齐其余必填和选填字段


class EventCreateResponse(BaseModel):
    event_id: str
    trace_id: str
    status: str
    # TODO: 定义 event_id, trace_id, status


@app.get("/health")
def health_check():
    return {"status": "ok"}
    # TODO: 返回 {"status": "ok"}


@app.post("/events", response_model=EventCreateResponse)
def create_event(payload: EventCreateRequest):
    trace_id = payload.trace_id or f"trc_{uuid4().hex[:12]}"
    resp = EventCreateResponse(event_id="6789", trace_id=trace_id, status="accepted")
    return resp
    # TODO: 生成 event_id，处理 trace_id（有就沿用，没有就生成），返回 EventCreateResponse
