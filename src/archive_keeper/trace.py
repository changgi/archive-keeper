"""실행 추적 — 입력·근거·도구호출·최종행동을 한 파일에 남깁니다.

LangChain 콜백으로 그래프의 모든 run(에이전트·도구·모델)을 받아
LangSmith run tree와 같은 모양(id·parent_id·run_type·inputs·outputs·
start_time·end_time·status)으로 저장합니다.

- `LANGSMITH_API_KEY`가 있으면 LangChain 자체 추적기가 같은 실행을
  LangSmith로도 보냅니다(코드 변경 없음). 이 레코더는 오프라인에서도
  동일한 내용을 남기기 위한 로컬 사본입니다.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler

_MAX_TEXT = 4000


def _safe(value: Any, depth: int = 0) -> Any:
    if depth > 6:
        return "…"
    if isinstance(value, str):
        return value if len(value) <= _MAX_TEXT else value[:_MAX_TEXT] + f"…(+{len(value) - _MAX_TEXT})"
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    if isinstance(value, dict):
        return {str(k): _safe(v, depth + 1) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_safe(v, depth + 1) for v in value]
    if isinstance(value, UUID):
        return str(value)
    return repr(value)[:400]


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


class TraceRecorder(BaseCallbackHandler):
    """LangChain 콜백 → JSON/Markdown 실행 기록."""

    def __init__(self, meta: dict[str, Any]):
        self.meta = meta
        self.runs: list[dict[str, Any]] = []
        self._index: dict[str, dict[str, Any]] = {}
        self.marks: list[dict[str, Any]] = []

    # --- 내부 -------------------------------------------------------------
    def _open(self, run_id: UUID | None, parent: UUID | None, kind: str, name: str, inputs: Any) -> None:
        rid = str(run_id) if run_id else f"local-{len(self.runs)}"
        row = {
            "id": rid,
            "parent_id": str(parent) if parent else None,
            "run_type": kind,
            "name": name,
            "inputs": _safe(inputs),
            "outputs": None,
            "start_time": _now(),
            "end_time": None,
            "status": "running",
            "error": None,
        }
        self.runs.append(row)
        self._index[rid] = row

    def _close(self, run_id: UUID | None, outputs: Any = None, error: Any = None) -> None:
        row = self._index.get(str(run_id)) if run_id else None
        if not row:
            return
        row["end_time"] = _now()
        if error:
            text = repr(error)
            if "GraphInterrupt" in text or "interrupt" in text.lower():
                row["status"] = "interrupted"
                row["error"] = "HumanInTheLoop 승인 대기로 중단됨"
            else:
                row["status"] = "error"
                row["error"] = _safe(error)
        else:
            row["status"] = "success"
        if outputs is not None:
            row["outputs"] = _safe(outputs)

    # --- 체인 -------------------------------------------------------------
    def on_chain_start(self, serialized, inputs, *, run_id=None, parent_run_id=None, **kwargs):
        name = (serialized or {}).get("name") or (serialized or {}).get("id") or "chain"
        if isinstance(name, list):
            name = name[-1]
        self._open(run_id, parent_run_id, "chain", str(name), inputs)

    def on_chain_end(self, outputs, *, run_id=None, parent_run_id=None, **kwargs):
        self._close(run_id, outputs)

    def on_chain_error(self, error, *, run_id=None, parent_run_id=None, **kwargs):
        self._close(run_id, None, error)

    # --- 도구 -------------------------------------------------------------
    def on_tool_start(self, serialized, input_str, *, run_id=None, parent_run_id=None, inputs=None, **kwargs):
        name = (serialized or {}).get("name") or "tool"
        payload = inputs if inputs is not None else input_str
        self._open(run_id, parent_run_id, "tool", str(name), payload)

    def on_tool_end(self, output, *, run_id=None, parent_run_id=None, **kwargs):
        content = getattr(output, "content", output)
        self._close(run_id, content)

    def on_tool_error(self, error, *, run_id=None, parent_run_id=None, **kwargs):
        self._close(run_id, None, error)

    # --- 모델 -------------------------------------------------------------
    def on_chat_model_start(self, serialized, messages, *, run_id=None, parent_run_id=None, **kwargs):
        name = (serialized or {}).get("name") or "chat_model"
        tail = messages[-1] if messages else []
        self._open(run_id, parent_run_id, "llm", str(name), {"messages_tail": tail})

    def on_llm_end(self, response, *, run_id=None, parent_run_id=None, **kwargs):
        try:
            gen = response.generations[0][0]
            out = {"text": getattr(gen, "text", ""), "message": _safe(getattr(gen, "message", None))}
        except Exception:  # noqa: BLE001 - 추적은 실패해도 실행을 막지 않습니다
            out = {"raw": _safe(str(response))}
        self._close(run_id, out)

    def on_llm_error(self, error, *, run_id=None, parent_run_id=None, **kwargs):
        self._close(run_id, None, error)

    # --- 실행 중 사건(승인·중단·결정) --------------------------------------
    def mark(self, kind: str, **data: Any) -> None:
        self.marks.append({"kind": kind, "at": _now(), **_safe(data)})

    # --- 산출 -------------------------------------------------------------
    def payload(self) -> dict[str, Any]:
        return {
            "trace_id": self.meta.get("run_id"),
            "meta": self.meta,
            "runs": self.runs,
            "marks": self.marks,
            "summary": self.summary(),
        }

    def summary(self) -> dict[str, Any]:
        tools = [r for r in self.runs if r["run_type"] == "tool"]
        llms = [r for r in self.runs if r["run_type"] == "llm"]
        return {
            "total_runs": len(self.runs),
            "tool_calls": [r["name"] for r in tools],
            "tool_call_count": len(tools),
            "model_calls": len(llms),
            "interrupts": len([r for r in self.runs if r["status"] == "interrupted"]),
            "errors": [r["name"] for r in self.runs if r["status"] == "error"],
        }

    def write(self, json_path: Path, md_path: Path) -> None:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(self.payload(), ensure_ascii=False, indent=2), encoding="utf-8")
        md_path.write_text(self.to_markdown(), encoding="utf-8")

    def to_markdown(self) -> str:
        m = self.meta
        lines = [
            f"# 실행 기록 — {m.get('title', m.get('run_id'))}",
            "",
            f"- 실행 ID: `{m.get('run_id')}`",
            f"- 이벤트: `{m.get('event_id')}` / 스레드 `{m.get('thread_id')}`",
            f"- 모드: {m.get('mode')} · 모델: `{m.get('model')}`",
            f"- 시작: {m.get('started_at')}",
            "",
            "## 판단",
            "",
            f"- 중복·중요도: **{m.get('materiality', '-')}**",
            f"- 최종 행동: **{m.get('action', '-')}**",
            f"- 이유: {m.get('reason', '-')}",
            "",
            "## 도구 호출 (근거 수집 순서)",
            "",
            "| # | 시각 | 도구 | 입력 | 결과(요약) |",
            "|---|---|---|---|---|",
        ]
        i = 0
        for r in self.runs:
            if r["run_type"] != "tool":
                continue
            i += 1
            inp = json.dumps(r["inputs"], ensure_ascii=False)
            out = json.dumps(r["outputs"], ensure_ascii=False) if r["outputs"] is not None else ""
            lines.append(
                f"| {i} | {r['start_time'][11:19]} | `{r['name']}` | {_cell(inp, 90)} | {_cell(out, 110)} |"
            )
        if self.marks:
            lines += ["", "## 승인·중단", "", "| 시각 | 종류 | 내용 |", "|---|---|---|"]
            for mk in self.marks:
                body = {k: v for k, v in mk.items() if k not in ("kind", "at")}
                lines.append(f"| {mk['at'][11:19]} | {mk['kind']} | {_cell(json.dumps(body, ensure_ascii=False), 160)} |")
        s = self.summary()
        lines += [
            "",
            "## 요약",
            "",
            f"- run {s['total_runs']}개 · 도구 {s['tool_call_count']}회 · 모델 {s['model_calls']}회",
            f"- 오류: {', '.join(s['errors']) if s['errors'] else '없음'}",
            "",
        ]
        return "\n".join(lines)


def _cell(text: str, width: int) -> str:
    text = (text or "").replace("\n", " ").replace("|", "/")
    return text if len(text) <= width else text[: width - 1] + "…"
