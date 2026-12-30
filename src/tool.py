from pydantic import BaseModel, Field
from datetime import datetime

MOCK_DEVICE_LOGS: dict[str, list[dict[str, Any]]] = {
    "gw-01": [
        {
            "timestamp": "2026-12-30T08:00:00+00:00",  # 故意放一条窗外历史日志，验证过滤生效
            "level": "INFO",
            "service": "heartbeatd",
            "message": "heartbeat ok, rtt=12ms",
        },
        {
            "timestamp": "2026-12-30T09:58:12+00:00",  # 事发时间窗内的关键证据
            "level": "ERROR",
            "service": "heartbeatd",
            "message": "heartbeatd exited unexpectedly with code 137 (OOM killed)",
        },
    ],
    "gw-02": [
        {
            "timestamp": "2026-12-29T10:00:00+00:00",  # 事发时间窗内无日志，模拟证据缺失
            "level": "INFO",
            "service": "heartbeatd",
            "message": "heartbeat ok, rtt=15ms",
        },
    ],
}

MOCK_NODE_STATUS: dict[str, dict[str, Any]] = {
    "gw-01": {
        "device_id": "gw-01",
        "network_reachable": True,
        "heartbeat_process": "exited",
        "firmware_version": "v2.3.1",
        "last_heartbeat": "2026-12-30T09:57:50+00:00",
    },
    "gw-02": {
        "device_id": "gw-02",
        "network_reachable": True,
        "heartbeat_process": "unknown",
        "firmware_version": "v2.3.1",
        "last_heartbeat": "2026-12-30T09:55:00+00:00",
    },
}

class QueryLogsInput(BaseModel):
    device_id:str = Field(min_length=1)
    start_time:datetime
    end_time:datetime

    @model_validator(mode="after")
    def check_time_window(self):
        if self.start_time.tzinfo is None:
            self.start_time.replace(tzinfo=timezone.utc)
        if self.end_time.tzinfo is None:
            self.end_time.replace(tzinfo=timezone.utc)

        if self.end_time > self.start_time:
            raise ValueError("end_time must be after start_time")
        if self.end_time - self.start_time > timedelta(days=1):
            raise ValueError("time window must be less than 1 day")
        return self

class QueryNodeStatusInput(BaseModel):
    device_id:str = Field(min_length=1)

class ToolResult(BaseModel):
    ok:bool
    tool_name:str
    evidence_id:str|None=None
    data:dict[str,Any]|list[Any]|None=None
    error:str|None=None

def query_device_logs(args: QueryLogsInput) -> ToolResult:
    dev_item = MOCK_DEVICE_LOGS.get(args.device_id)
    if dev_item is None:
        return ToolResult(
            ok=True,
            tool_name="query_device_logs",
            data=[],
            error=f"device {args.device_id} not found",
        )

    data = []
    for dev_dict in dev_item:
        formot_time = datetime.fromisoformat(dev_dict["timestamp"])
        if args.start_time <= formot_time <= args.end_time:
            data.append(dev_dict)

    if not data:
        return ToolResult(
            ok=True,
            tool_name="query_device_logs",
            data=[],
            error="no logs found in the specified time window",
        )
    else:
        return ToolResult(
            ok=True,
            tool_name="query_device_logs",
            data=data,
            evidence_id=f"ev_log_{uuid4().hex[:8]}",
        )
            

def query_node_status(args:QueryNodeStatusInput)->ToolResult:
    node_item = MOCK_NODE_STATUS.get(args.device_id)
    if node_item is None:
        return ToolResult(
            ok=True,
            tool_name="query_node_status",
            data=None,
            error=f"device {args.device_id} not found",
        )
    else:
        return ToolResult(
            ok=True,
            tool_name="query_node_status",
            data=node_item,
            evidence_id=f"ev_node_{uuid4().hex[:8]}",
        )

Tool_REGISTRY = {
        "query_device_logs":(QueryLogsInput,query_device_logs,"按设备编号和时间窗查询只读运行日志"),
        "query_node_status": (QueryNodeStatusInput, query_node_status,"按设备编号查询节点当前状态")
    }

def execute_tool(name:str, raw_args:dict[str,Any]) ->ToolResult:
    if name not in Tool_REGISTRY:
        return ToolResult(
            ok=False,
            tool_name=name,
            error=f"tool {name} not found",
        )
    input_model,exec_func,_ =Tool_REGISTRY[name]
    try:
        args = input_model.model_validate(raw_args)
    except ValidationError as e:
        return ToolResult(
            ok=False,
            tool_name=name,
            error=f"validation error: {e}",
        )
    return exec_func(args)
    
    
    
    
    


def get_openai_tools_schema() -> list[dict[str,Any]]:
    tools_schema = []
    for name,(input_model,_,desc) in Tool_REGISTRY.items():
        tool = {}
        tool["type"] = "function"
        tool["function"] = {
            "name": name,
            "description" : desc,
            "parameters":input_model.model_json_schema()
        }
        tools_schema.append(tool)
    return tools_schema

    

    
