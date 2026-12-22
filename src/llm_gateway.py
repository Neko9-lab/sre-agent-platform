import os
from pathlib import Path
from typing import Any

import litellm
import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()


class ModelTarget(BaseModel):
    model: str
    api_base_env: str | None = None
    api_key_env: str
    timeout: int = 30

    def resolve_credentials(self) -> tuple[str | None, str]:
        """
        TODO 1：从环境变量读取 (api_base, api_key) 并返回。
        要求：
        1. 用 os.getenv(self.api_key_env) 读 api_key；如果为空（None 或 ""），
           用 `raise ValueError(f"缺少环境变量: {self.api_key_env}")` 报错。
        2. 如果 self.api_base_env 不为 None，用 os.getenv(self.api_base_env) 读 api_base，
           否则 api_base = None。
        3. 返回 (api_base, api_key)。

        [Python 提示] 判断空值可以直接写 `if not api_key:`；
        判断非 None 写 `if self.api_base_env is not None:`。
        """
        api_key = os.getenv(self.api_key_env)

        if not api_key:
            raise ValueError(f"缺少环境变量: {self.api_key_env}")

        if self.api_base_env is not None:
            api_base = os.getenv(self.api_base_env) or None
        else:
            api_base = None
        return api_base, api_key


class RoleConfig(BaseModel):
    primary: ModelTarget
    fallbacks: list[ModelTarget] = Field(default_factory=list)


class LLMGateway:
    def __init__(self, config_path: str = "config/models.yaml") -> None:
        # 自动检测是否配置了 Langfuse，配置了就开启全链路追踪
        if os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
            litellm.success_callback = ["langfuse"]
            litellm.failure_callback = ["langfuse"]
        litellm.drop_params = True
        self.roles: dict[str, RoleConfig] = {}

        """
        TODO 2：读取 YAML 配置并填充 self.roles。
        要求：
        1. 用 Path(config_path).read_text(encoding="utf-8") 读文件，
           再传给 yaml.safe_load(...) 得到字典 data。
        2. 取出 raw_roles = data.get("roles", {})。
        3. 遍历 raw_roles 的键值对 (role_name, cfg)，调用
           RoleConfig.model_validate(cfg) 校验后存入 self.roles[role_name]。

        [Python 提示] 遍历字典写 `for role_name, cfg in raw_roles.items():`。
        """
        text = Path(config_path).read_text(encoding="utf-8")
        data = yaml.safe_load(text) or {}
        raw_roles = data.get("roles", {})
        for role_name, cfg in raw_roles.items():
            self.roles[role_name] = RoleConfig.model_validate(cfg)

    def complete(
        self,
        role: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        response_format: dict[str, Any] | None = None,
        stream: bool = False,
        temperature: float | None = None,
        extra_body: dict[str, Any] | None = None,
    ) -> Any:
        """
        TODO 3：按逻辑角色调用模型，主模型失败时自动降级到 fallbacks。
        要求：
        1. 如果 role 不在 self.roles 里（`if role not in self.roles:`），抛出 ValueError。
        2. 构造候选列表：
           role_cfg = self.roles[role]
           candidates = [role_cfg.primary, *role_cfg.fallbacks]
        3. 定义 last_error: Exception | None = None，遍历 candidates：
           - 在 `try:` 块内：
             a) 调用 target.resolve_credentials() 拿到 api_base, api_key。
             b) 组装基础参数字典 kwargs = {
                    "model": target.model,
                    "messages": messages,
                    "api_key": api_key,
                    "timeout": target.timeout,
                    "stream": stream,
                }
             c) 仅当不为 None 时，才往 kwargs 里加可选键：
                api_base / tools / response_format / temperature / extra_body；
                若 stream 为 True，额外加 kwargs["stream_options"] = {"include_usage": True}。
             d) 调用 `return litellm.completion(**kwargs)`（**kwargs 类似把字典展开成命名参数）。
           - 在 `except Exception as exc:` 块内：
             a) 记录 last_error = exc
             b) 打印清晰的降级日志，包含 target.model 和 exc，继续循环试下一个候选。
        4. 如果循环结束还没成功，抛出 `RuntimeError(f"角色 {role} 所有模型均调用失败: {last_error}")`。
        """
        if role not in self.roles:
            raise ValueError(f"{role} is not in model config")
        role_cfg = self.roles[role]
        candidates = [role_cfg.primary, *role_cfg.fallbacks]
        last_error: Exception | None = None
        for target in candidates:
            try:
                api_base, api_key = target.resolve_credentials()
                kwargs = {
                    "model": target.model,
                    "messages": messages,
                    "api_key": api_key,
                    "timeout": target.timeout,
                    "stream": stream,
                }
                if api_base is not None:
                    kwargs["api_base"] = api_base
                if tools is not None:
                    kwargs["tools"] = tools
                if temperature is not None:
                    kwargs["temperature"] = temperature
                if extra_body is not None:
                    kwargs["extra_body"] = extra_body
                if stream:
                    kwargs["stream_options"] = {"include_usage": True}
                if response_format is not None:
                    kwargs["response_format"] = response_format
                return litellm.completion(**kwargs)
            except Exception as exc:
                last_error = exc
                print(f"模型{target.model}  异常{exc}")
        raise RuntimeError(
            f"角色 {role} 所有模型均调用失败: {last_error}"
        ) from last_error
