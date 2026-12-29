import os
from typing import Any

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()

DEFAULT_DATABASE_URL = "postgresql://sre:sre_dev_password@localhost:5432/sre_agent"


def get_database_url() -> str:
    return os.getenv("DATABASE_URL") or DEFAULT_DATABASE_URL


def init_db() -> None:
    create_table_sql = """
    CREATE EXTENSION IF NOT EXISTS vector;
    CREATE TABLE IF NOT EXISTS events (
        event_id TEXT PRIMARY KEY,
        device_id TEXT NOT NULL,
        event_type TEXT NOT NULL,
        alert_time TIMESTAMPTZ NOT NULL,
        trace_id TEXT NOT NULL,
        description TEXT,
        firmware_version TEXT,
        error_code TEXT,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        UNIQUE (device_id, event_type, alert_time)
    );
    """
    # TODO: 用 psycopg.connect(get_database_url()) 执行上面的建表语句
    with psycopg.connect(get_database_url()) as conn:
        with conn.cursor()as cur:
            cur.execute(create_table_sql)

def save_event(
    *,
    event_id: str,
    device_id: str,
    event_type: str,
    alert_time: Any,
    trace_id: str,
    description: str | None = None,
    firmware_version: str | None = None,
    error_code: str | None = None,
) -> tuple[str, bool]:
    """返回 (最终的 event_id, 是否为新插入 True/False)"""
    # TODO:
    # 1. INSERT ... ON CONFLICT (device_id, event_type, alert_time) DO NOTHING RETURNING event_id
    # 2. 如果 fetchone() 有值，返回 (row["event_id"], True)
    # 3. 如果为 None，SELECT 原记录的 event_id，返回 (row["event_id"], False)
    save_event_sql = """
    INSERT INTO events (event_id,device_id,event_type,alert_time,trace_id,description,firmware_version,error_code) 
    VALUES(%s, %s, %s, %s, %s, %s, %s, %s) 
    ON CONFLICT(device_id,event_type,alert_time) DO NOTHING RETURNING event_id
    """
    get_event_id_sql = "SELECT event_id FROM events WHERE device_id=%s AND event_type=%s AND alert_time=%s"
    with psycopg.connect(get_database_url(),row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(save_event_sql,(event_id,device_id,event_type,alert_time,trace_id,description,firmware_version,error_code))
            row = cur.fetchone()
            if row is not None:
                return (row["event_id"],True)
            else:
                cur.execute(get_event_id_sql,(device_id,event_type,alert_time))
                row = cur.fetchone()
                return (row["event_id"],False)
                
def get_event(event_id: str) -> dict[str, Any] | None:
    # TODO: 按 event_id 查一条完整记录，查不到返回 None
    get_event_sql = "SELECT * FROM events WHERE event_id=%s"
    with psycopg.connect(get_database_url(),row_factory=dict_row) as conn:
        with conn.cursor()as cur:
            cur.execute(get_event_sql,(event_id,))
            row = cur.fetchone()
            return row
