import json
from types import SimpleNamespace
from typing import Any

from src.router import RequestRouter


class Fakegateway:
    def __init__(self, content: str):
        self.content = content

    def complete(self, **kwargs) -> Any:
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self.content))]
        )


def test_route_diagnose() -> None:
    payload = json.dumps(
        {"intent": "sre_diagnose", "confidence": 0.5, "reason": "123456"}
    )
    router = RequestRouter(Fakegateway(payload))
    decision = router.route("网关心跳超时")

    # 3. 断言返回结果符合预期
    assert decision.intent == "sre_diagnose"
    assert decision.confidence == 0.5
    assert decision.reason == "123456"


def test_route_general() -> None:
    payload = json.dumps(
        {"intent": "general_qa", "confidence": 0.5, "reason": "123456"}
    )
    router = RequestRouter(Fakegateway(payload))
    decision = router.route("网关自动重启")

    # 3. 断言返回结果符合预期
    assert decision.intent == "general_qa"
    assert decision.confidence >= 0
    assert decision.reason == "123456"


def test_route_human() -> None:
    payload = json.dumps(
        {"intent": "escalate_human", "confidence": 0.5, "reason": "123456"}
    )
    router = RequestRouter(Fakegateway(payload))
    decision = router.route("网关无法连接")

    # 3. 断言返回结果符合预期
    assert decision.intent == "escalate_human"
    assert decision.confidence == 0.5
    assert decision.reason == "123456"


def test_route_goback() -> None:
    payload = json.dumps("json")
    router = RequestRouter(Fakegateway(payload))
    decision = router.route("网关无法连接")

    # 3. 断言返回结果符合预期
    assert (
        decision.intent == "general_qa"
        and decision.confidence == 0.0
        and decision.reason == "路由解析失败，降级默认问答"
    )
