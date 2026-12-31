from pydantic import BaseModel,Field,model_validator
from typing import Any, Literal
from src.tool import get_openai_tools_schema,ToolResult,execute_tool
import json

class ToolCallRecord(BaseModel):
    step:int 
    tool_name:str
    arguments:dict[str,Any]
    ok:bool
    evidence_id:str|None=None
    error:str|None=None

class AgentResult(BaseModel):
    answer:str
    status:Literal["completed", "max_steps_reached"]
    steps:int
    evidence_ids:list[str]
    tool_calls:list[ToolCallRecord]

def run_agent_loop(user_prompt:str,gateway:Any,role:str="worker",max_steps:int=5) -> AgentResult:
    messages = [
        {"role": "system","content": "你现在是一名工程排障助手，请根据工具下结论，证据不足不得猜测，返回并进行情况说明"},
        {"role":"user","content":user_prompt}
    ]
    evidence_ids = []
    tool_calls_log = []
    tools_schema = get_openai_tools_schema() 
    
    for step in range(1,max_steps+1):
        resp = gateway.complete(role = role,messages = messages,tools = tools_schema,temperature = 0.0)
        msg = resp.choices[0].message
        if not msg.tool_calls:
            return AgentResult(answer = msg.content or "",status = "completed",steps = step,evidence_ids = evidence_ids,tool_calls = tool_calls_log)
        messages.append({"role":"assistant","content":msg.content,"tool_calls":[tc.model_dump() for tc in msg.tool_calls]})
        for tc in msg.tool_calls:
            arg = None
            result = None
            raw_args = {}
            try:
                arg = json.loads(tc.function.arguments)
            except json.JSONDecodeError as e:
                result = ToolResult(ok = False,tool_name = tc.function.name,error = f"invalid JSON arguments: {e}")
            else:
                if not isinstance(arg, dict):
                    result = ToolResult(ok = False,tool_name = tc.function.name,error ="arg must be dict")
                else:
                    result = execute_tool(tc.function.name,arg) 
                    raw_args = arg
            if result.evidence_id:
                evidence_ids.append(result.evidence_id)
            tcr = ToolCallRecord(step = step,tool_name = tc.function.name,arguments = raw_args,ok=result.ok,evidence_id=result.evidence_id,error=result.error)
            tool_calls_log.append(tcr)
            messages.append({"role":"tool","tool_call_id":tc.id,"content":result.model_dump_json()})
    if step == max_steps:
        return AgentResult(answer=msg.content or "达到最大步数上限，未能完成诊断",status = "max_steps_reached",steps = max_steps,evidence_ids = evidence_ids,tool_calls = tool_calls_log)

    #