from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from src.llm_gateway import LLMGateway


# 1. 定义路由结果结构（SRE 故障分诊的 3 个去向）
class RouteDecision(BaseModel):
    intent: Literal["sre_diagnose", "general_qa", "escalate_human"] = Field(
        description="sre_diagnose=需要查日志/指标排查故障；general_qa=普通技术问答；escalate_human=高危或信息严重不足需人工介入"
    )
    confidence: float = Field(ge=0.0, le=1.0, description="置信度，0到1之间")
    reason: str = Field(description="一句简短的判断理由")


SYSTEM_PROMPT = """你是企业级 SRE 故障分诊路由器。
请根据用户输入判断处理路径，并严格按 JSON Schema 返回结果，不要输出多余解释。"""


class RequestRouter:
    def __init__(self, gateway: LLMGateway) -> None:
        self.gateway = gateway

    def route(self, user_query: str) -> RouteDecision:
        """
        TODO 1：构造 messages 和 response_format。
        - messages 包含 system（SYSTEM_PROMPT）和 user（user_query）两条。
        - response_format 用 OpenAI 兼容的 json_schema 格式：
          {
              "type": "json_schema",
              "json_schema": {
                  "name": "RouteDecision",
                  "strict": True,
                  "schema": RouteDecision.model_json_schema(),
              },
          }

        TODO 2：调用 self.gateway.complete(...)
        - role="router"
        - temperature=0.0（路由要确定性）
        - 传入 messages 和 response_format
        - 从返回对象里取出文本：raw_content = resp.choices[0].message.content or ""

        TODO 3：校验与兜底
        - 用 RouteDecision.model_validate_json(raw_content) 解析并返回。
        - 捕获 (ValidationError, Exception)：
          1) 先打印错误日志和 raw_content 前 200 字符；
          2) 兜底返回 RouteDecision(intent="general_qa", confidence=0.0, reason="路由解析失败，降级默认问答")
        """
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_query},
        ]
        response_format = {
            "type": "json_schema",
            "json_schema": {
                "name": "RouteDecision",
                "strict": True,
                "schema": {
                    **RouteDecision.model_json_schema(),
                    "additionalProperties": False,
                },
            },
        }

        raw_content = ""
        try:
            resp = self.gateway.complete(
                role="router",
                messages=messages,
                response_format=response_format,
                temperature=0.0,
            )

            raw_content = resp.choices[0].message.content or ""

            return RouteDecision.model_validate_json(raw_content)

        except Exception as exc:
            print(f"exception={exc} raw_content={raw_content[:200]}")
        return RouteDecision(
            intent="general_qa", confidence=0.0, reason="路由解析失败，降级默认问答"
        )
