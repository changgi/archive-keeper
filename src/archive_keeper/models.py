"""모델 선택 — 실제 모델과 재현(replay) 모드.

`--mode live`는 LangChain의 `init_chat_model`로 실제 모델(기본
`anthropic:claude-sonnet-4-5`, `openai:gpt-5.1`, `google_genai:gemini-3-pro`
등)을 붙입니다.

`--mode replay`는 시나리오 파일에 적힌 모델 응답 순서를 재생하는
`ReplayChatModel`을 씁니다. 모델 토큰 생성만 고정될 뿐, 도구 실행·상태 변화·
승인 중단·산출물 생성은 모두 실제 코드가 수행합니다. API 키 없이도 심사자가
같은 궤적을 그대로 재현할 수 있게 하려는 장치이며, README에 명시했습니다.
분기(`branch`)는 직전 도구의 실제 계산 결과를 읽어 선택하므로, 프로필이 달라지면
같은 시나리오에서도 다른 행동이 나옵니다.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, Sequence

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult


def _last_tool_payload(messages: Sequence[BaseMessage]) -> dict[str, Any]:
    for m in reversed(messages):
        if getattr(m, "type", "") == "tool":
            content = m.content
            try:
                data = json.loads(content if isinstance(content, str) else json.dumps(content))
            except Exception:  # noqa: BLE001
                return {}
            return data if isinstance(data, dict) else {}
    return {}


class ReplayChatModel(BaseChatModel):
    steps: list[dict[str, Any]] = []
    cursor: int = 0
    model_name: str = "replay-scripted"

    @property
    def _llm_type(self) -> str:
        return "replay-scripted"

    @property
    def _identifying_params(self) -> dict[str, Any]:
        return {"model_name": self.model_name}

    def bind_tools(self, tools, **kwargs):  # 도구 목록은 시나리오가 이미 알고 있습니다
        return self

    def _next(self, messages: Sequence[BaseMessage]) -> AIMessage:
        i = self.cursor
        self.cursor += 1
        if i >= len(self.steps):
            return AIMessage(content="완료했습니다.")
        step = self.steps[i]
        calls = step.get("tool_calls", [])
        if "branch" in step:
            cond = step["branch"]
            data = _last_tool_payload(messages)
            value = data.get(cond.get("field", ""))
            expected = cond.get("equals", True)
            calls = step["if_true"] if bool(value) == bool(expected) else step["if_false"]
        return AIMessage(
            content=step.get("text", ""),
            tool_calls=[
                {"name": call["name"], "args": call.get("args", {}), "id": call.get("id", f"call_{i}_{n}")}
                for n, call in enumerate(calls)
            ],
        )

    def _generate(self, messages: Sequence[BaseMessage], stop=None, run_manager=None, **kwargs) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=self._next(messages))])

    async def _agenerate(self, messages: Sequence[BaseMessage], stop=None, run_manager=None, **kwargs) -> ChatResult:
        await asyncio.sleep(0)
        return self._generate(messages, stop=stop, run_manager=run_manager, **kwargs)


def build_model(mode: str, model_name: str, scenario: dict[str, Any] | None = None) -> BaseChatModel:
    if mode == "replay":
        return ReplayChatModel(steps=list((scenario or {}).get("steps", [])))
    if mode == "live":
        from langchain.chat_models import init_chat_model

        # 망분리·로컬 sLLM: OpenAI 호환 엔드포인트를 가리키면 같은 코드가 그대로 돈다.
        #   ARCHIVE_KEEPER_BASE_URL=http://127.0.0.1:11434/v1  ARCHIVE_KEEPER_MODEL=openai:qwen2.5:14b
        import os

        base_url = os.environ.get("ARCHIVE_KEEPER_BASE_URL", "").strip()
        kwargs = {"base_url": base_url} if base_url else {}
        # Gemini 3.x thinking 수준 제어(선택): ARCHIVE_KEEPER_THINKING_LEVEL=low|medium|high
        thinking_level = os.environ.get("ARCHIVE_KEEPER_THINKING_LEVEL", "").strip()
        if thinking_level and model_name.startswith("google_genai:"):
            kwargs["thinking_level"] = thinking_level
        return init_chat_model(model_name, **kwargs)
    raise ValueError(f"알 수 없는 mode: {mode}")
