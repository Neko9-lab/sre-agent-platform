from contextlib import asynccontextmanager
from datetime import datetime
from uuid import uuid4

import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .db import db_get_event, db_save_event, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)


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


class EventDetailResponse(BaseModel):
    event_id: str = Field(min_length=1)
    device_id: str = Field(min_length=1)
    event_type: str = Field(min_length=1)
    alert_time: datetime
    trace_id: str | None = None
    description: str | None = None
    firmware_version: str | None = None
    error_code: str | None = None
    created_at: datetime


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/events/{event_id}", response_model=EventDetailResponse)
def get_event(event_id: str):
    dic = None
    try:
        dic = db_get_event(event_id)
    except psycopg.OperationalError as e:
        raise HTTPException(status_code=503, detail=f"Database Error: {str(e)}")
    if dic is None:
        raise HTTPException(status_code=404, detail="Event not found")

    return dic


@app.post("/events", response_model=EventCreateResponse)
def create_event(payload: EventCreateRequest):
    trace_id = payload.trace_id or f"trc_{uuid4().hex[:12]}"
    event_id = f"evt_{uuid4().hex[:12]}"
    try:
        res_event_id, created = db_save_event(
            event_id=event_id,
            trace_id=trace_id,
            **payload.model_dump(exclude={"trace_id"}),
        )
    except psycopg.OperationalError as e:
        raise HTTPException(status_code=503, detail=f"Database Error: {str(e)}")
    resp = EventCreateResponse(
        event_id=res_event_id,
        trace_id=trace_id,
        status="accepted" if created else "duplicate",
    )
    return resp
