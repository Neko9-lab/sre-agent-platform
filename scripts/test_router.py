import json
from types import SimpleNamespace

from src.router import RequestRouter


class Fakegateway:
    def __init__(self, content: str):
        self.content = content

    def complete(self, **kwargs) -> any:
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self.content))]
        )


def test_route_diagnose() -> None:
    payload = json.dumps(
        {"intent": "general_qa", "confidence": 0.5, "reason": "123456"}
    )
    router = RequestRouter(Fakegateway(payload))
    decision = router.route("网关心跳超时")

    # 3. 断言返回结果符合预期
    assert decision.intent == "general_qa"
    assert decision.confidence == 0.5
