from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Dict, List, Optional, TypedDict

from langgraph.graph import END, StateGraph

from app.core.config import settings

from app.services.llm import LLM
from app.services.tools.types import ToolResult
from app.services.tools.weather import weather_tool


EXTRACT_MAX_TOKENS = 512
PLAN_MAX_TOKENS = int(settings.gemini_max_output_tokens)


class TravelState(TypedDict, total=False):
    # Inputs
    llm: LLM
    agent_system_prompt: Optional[str]
    messages: List[Dict[str, str]]
    tools_enabled: List[str]
    user_text: str

    # Working state
    constraints: Dict[str, Any]
    destination: Optional[str]
    missing_fields: List[str]

    # Tool context (persisted separately via callback)
    tool_text: Optional[str]

    # Output
    reply: str


EmitToolMessage = Callable[[List[ToolResult]], Awaitable[str]]


@dataclass(frozen=True)
class WorkflowResult:
    reply_text: str


_JSON_OBJ_RE = re.compile(r"\{[\s\S]*\}")


def _safe_json_loads(text: str) -> Optional[dict[str, Any]]:
    try:
        return json.loads(text)
    except Exception:
        m = _JSON_OBJ_RE.search(text or "")
        if not m:
            return None
        try:
            return json.loads(m.group(0))
        except Exception:
            return None


async def _extract_constraints(state: TravelState) -> TravelState:
    llm = state["llm"]
    history = list(state.get("messages") or [])
    user_text = state.get("user_text") or ""

    extractor_prompt = (
        "You are a travel-planning assistant extracting structured constraints. "
        "Return STRICT JSON only (no markdown) with keys:\n"
        "- destination (string or null)\n"
        "- dates (string or null)\n"
        "- budget (string or null)\n"
        "- travelers (string or null)\n"
        "- interests (string or null)\n"
        "- missing_fields (array of strings)\n"
        "- clarifying_question (string)\n"
        "If destination is missing, include it in missing_fields and ask for it.\n"
        f"Latest user message: {user_text!r}"
    )

    text = await llm.reply(
        system_prompt=None,
        messages=[*history, {"role": "user", "content": extractor_prompt}],
        max_tokens=EXTRACT_MAX_TOKENS,
    )
    obj = _safe_json_loads(text) or {}

    destination = (obj.get("destination") or "")
    if isinstance(destination, str):
        destination = destination.strip() or None
    else:
        destination = None

    missing = obj.get("missing_fields")
    if not isinstance(missing, list):
        missing = []
    missing = [str(x).strip() for x in missing if str(x).strip()]

    # Fallback heuristic if JSON extraction didn't work.
    if destination is None:
        m = re.search(r"\b(?:to|in|visit|going to)\s+([A-Za-z][A-Za-z\s\-']{2,60})", user_text, re.IGNORECASE)
        if m:
            destination = m.group(1).strip()
            if "destination" in missing:
                missing = [x for x in missing if x != "destination"]

    state["constraints"] = obj
    state["destination"] = destination
    state["missing_fields"] = missing
    return state


async def _maybe_ask_clarifying_question(state: TravelState) -> TravelState:
    destination = state.get("destination")
    missing = set(state.get("missing_fields") or [])

    if destination or ("destination" not in missing):
        # continue to tool/plan
        return state

    q = ((state.get("constraints") or {}).get("clarifying_question") or "").strip()
    if not q:
        q = "Where are you traveling to (city/country), and what dates are you considering?"

    state["reply"] = q
    return state


async def _maybe_fetch_weather(state: TravelState, emit_tool_message: EmitToolMessage) -> TravelState:
    # Only do this if the agent enables the weather tool.
    enabled = set([str(x).strip() for x in (state.get("tools_enabled") or []) if str(x).strip()])
    if "weather" not in enabled:
        return state

    destination = (state.get("destination") or "").strip()
    if not destination:
        return state

    tr = weather_tool(f"weather in {destination}")
    if tr is None:
        return state

    tool_text = await emit_tool_message([tr])
    state["tool_text"] = tool_text

    # Inject tool results into the LLM context as additional user context.
    msgs = list(state.get("messages") or [])
    msgs.append({"role": "user", "content": tool_text})
    state["messages"] = msgs
    return state


async def _draft_plan(state: TravelState) -> TravelState:
    # If we already set a reply (clarifying question), stop.
    if (state.get("reply") or "").strip():
        return state

    llm = state["llm"]
    system_prompt = state.get("agent_system_prompt")
    history = list(state.get("messages") or [])
    constraints = state.get("constraints") or {}

    plan_prompt = (
        "Create a travel plan with a clear structure:\n"
        "- Summary\n"
        "- Assumptions\n"
        "- Day-by-day itinerary (or an option list if dates are unclear)\n"
        "- Budget guidance\n"
        "- Packing / logistics\n"
        "- Risks / contingencies\n\n"
        "Use any tool results provided earlier as ground truth.\n\n"
        f"Extracted constraints JSON: {json.dumps(constraints, ensure_ascii=False)}"
    )

    reply = await llm.reply(
        system_prompt=system_prompt,
        messages=[*history, {"role": "user", "content": plan_prompt}],
        max_tokens=PLAN_MAX_TOKENS,
    )
    state["reply"] = (reply or "").strip() or "I couldn't generate a travel plan. Please try again."
    return state


def _build_graph(*, emit_tool_message: EmitToolMessage):
    g: StateGraph[TravelState] = StateGraph(TravelState)

    g.add_node("extract", _extract_constraints)
    g.add_node("clarify", _maybe_ask_clarifying_question)

    async def fetch_weather_node(state: TravelState) -> TravelState:
        return await _maybe_fetch_weather(state, emit_tool_message)

    g.add_node("weather", fetch_weather_node)
    g.add_node("plan", _draft_plan)

    g.set_entry_point("extract")
    g.add_edge("extract", "clarify")

    # If clarify produced a reply, end; else continue.
    def _clarify_router(state: TravelState) -> str:
        if (state.get("reply") or "").strip():
            return END
        return "weather"

    g.add_conditional_edges("clarify", _clarify_router)
    g.add_edge("weather", "plan")
    g.add_edge("plan", END)

    return g.compile()


async def run_travel_planner_workflow(
    *,
    llm: LLM,
    agent_system_prompt: Optional[str],
    messages: List[Dict[str, str]],
    tools_enabled: List[str],
    user_text: str,
    emit_tool_message: EmitToolMessage,
) -> WorkflowResult:
    """Run the LangGraph travel planner workflow.

    The workflow can:
    - Ask a clarifying question if key constraints are missing
    - Optionally fetch weather (if enabled) and inject it into context
    - Produce a structured travel plan

    Tool messages are persisted/broadcast via the provided callback so they appear
    in the UI before the assistant response.
    """

    graph = _build_graph(emit_tool_message=emit_tool_message)

    state: TravelState = {
        "llm": llm,
        "agent_system_prompt": agent_system_prompt,
        "messages": list(messages or []),
        "tools_enabled": list(tools_enabled or []),
        "user_text": user_text,
    }

    out: TravelState = await graph.ainvoke(state)
    reply = (out.get("reply") or "").strip()
    return WorkflowResult(reply_text=reply or "I couldn't generate a response. Please try again.")
