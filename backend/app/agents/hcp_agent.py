from __future__ import annotations

from dataclasses import dataclass
from datetime import date as date_cls
from typing import Any, Literal, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from app.tools.edit_interaction import edit_interaction
from app.tools.get_hcp_profile import get_hcp_profile
from app.tools.log_interaction import log_interaction
from app.tools.suggest_followups import suggest_followups
from app.tools.summarize_notes import summarize_notes
from app.tools.llm import get_primary_then_fallback


class AgentState(TypedDict):
    messages: list[BaseMessage]
    form_data: dict[str, Any]
    tool_called: str
    extracted_entities: dict[str, Any]
    session_id: str


TOOLS = [log_interaction, edit_interaction, get_hcp_profile, suggest_followups, summarize_notes]


def _should_continue(state: AgentState) -> Literal["tools", "__end__"]:
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and getattr(last, "tool_calls", None):
        return "tools"
    return "__end__"


def _last_tool_name(state: AgentState) -> str:
    for msg in reversed(state["messages"]):
        if isinstance(msg, AIMessage) and getattr(msg, "tool_calls", None):
            tc = msg.tool_calls[0]
            return tc.get("name") or ""
    return ""


async def _agent_node(state: AgentState) -> AgentState:
    primary, fallback = get_primary_then_fallback()
    llm = primary.bind_tools(TOOLS)

    current_date = date_cls.today().isoformat()
    form_data = state.get("form_data") or {}

    system = SystemMessage(
        content=(
            "You are an AI-first CRM assistant for life science field reps logging HCP interactions.\n"
            "You MUST decide the correct tool to call and call exactly ONE tool per turn.\n"
            "Tool selection rules:\n"
            "- New interaction description -> log_interaction(user_message, current_date)\n"
            "- Correction/update -> edit_interaction(correction_message, current_form_data)\n"
            "- 'Tell me about Dr. X' / profile -> get_hcp_profile(hcp_name)\n"
            "- 'What should I do next?' -> suggest_followups(interaction_summary)\n"
            "- 'Summarize this:' or voice-note -> summarize_notes(raw_notes)\n"
            "When calling edit_interaction you MUST pass current_form_data from state.\n"
            "When calling suggest_followups use topics_discussed + outcomes from the current form.\n"
            "After the tool returns, you will be called again to produce a short user-facing response.\n"
        )
    )

    # If last message is a tool message, respond to user (no more tool calls)
    last = state["messages"][-1]
    if last.type == "tool":
        tool_name = state.get("tool_called") or _last_tool_name(state)
        tool_output = getattr(last, "content", "")
        return {
            **state,
            "messages": state["messages"]
            + [
                AIMessage(
                    content=(
                        f"Tool called: {tool_name}. "
                        "I updated the interaction details based on your message."
                    )
                )
            ],
        }

    user_message = state["messages"][-1].content

    # Provide a structured context message so the model can choose the right tool args
    context = HumanMessage(
        content=(
            f"session_id={state.get('session_id')}\n"
            f"current_date={current_date}\n"
            f"current_form_data={form_data}\n\n"
            f"user_message:\n{user_message}"
        )
    )

    async def _invoke(bound_llm):
        return await bound_llm.ainvoke([system, context])

    try:
        ai = await _invoke(llm)
    except Exception:
        ai = await _invoke(fallback.bind_tools(TOOLS))

    tool_called = ""
    if getattr(ai, "tool_calls", None):
        tool_called = ai.tool_calls[0].get("name") or ""

    return {**state, "messages": state["messages"] + [ai], "tool_called": tool_called}


async def _post_tool_merge(state: AgentState) -> AgentState:
    """
    Merge tool output into state.form_data / extracted_entities.
    Tool output is carried as the last ToolMessage content.
    """
    last = state["messages"][-1]
    if last.type != "tool":
        return state

    tool_name = state.get("tool_called") or _last_tool_name(state)
    content = getattr(last, "content", "")

    # ToolNode returns tool message content as string; if it was dict/list, it's stringified JSON-ish.
    # For reliability, the API layer will parse tool outputs directly from ToolNode result object.
    extracted: dict[str, Any] = {}

    return {**state, "tool_called": tool_name, "extracted_entities": extracted}


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("agent_node", _agent_node)
    graph.add_node("tool_node", ToolNode(TOOLS))

    graph.set_entry_point("agent_node")
    graph.add_conditional_edges("agent_node", _should_continue, {"tools": "tool_node", "__end__": END})
    graph.add_edge("tool_node", "agent_node")

    return graph.compile()


@dataclass
class AgentResult:
    message: str
    form_updates: dict[str, Any]
    tool_called: str
    suggestions: list[str]


def _pretty_field_list(keys: list[str]) -> str:
    if not keys:
        return ""
    order = [
        "hcp_name",
        "interaction_type",
        "date",
        "time",
        "attendees",
        "topics_discussed",
        "materials_shared",
        "samples_distributed",
        "sentiment",
        "outcomes",
        "followup_actions",
        "ai_suggestions",
    ]
    ordered = [k for k in order if k in keys] + [k for k in keys if k not in order]
    labels = {
        "hcp_name": "HCP Name",
        "interaction_type": "Interaction Type",
        "date": "Date",
        "time": "Time",
        "attendees": "Attendees",
        "topics_discussed": "Topics",
        "materials_shared": "Materials",
        "samples_distributed": "Samples",
        "sentiment": "Sentiment",
        "outcomes": "Outcomes",
        "followup_actions": "Follow-up Actions",
        "ai_suggestions": "AI Suggested Follow-ups",
    }
    return ", ".join(labels.get(k, k) for k in ordered)


def _has_existing_form_data(form: dict[str, Any]) -> bool:
    if not form:
        return False
    for key, value in form.items():
        if key == "interaction_type" and value == "Meeting":
            continue
        if key == "sentiment" and value == "Neutral":
            continue
        if isinstance(value, str) and value.strip():
            return True
        if isinstance(value, list) and len(value) > 0:
            return True
        if isinstance(value, dict) and len(value) > 0:
            return True
    return False


def _is_meaningful_update(key: str, value: Any, current_value: Any, has_existing_data: bool) -> bool:
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return False
        if has_existing_data and key in ("date", "time"):
            # log_interaction auto-fills date/time defaults and should not overwrite existing values
            # during incremental updates unless routed through edit_interaction.
            return False
        if has_existing_data and key == "interaction_type" and text == "Meeting":
            return False
        if has_existing_data and key == "sentiment" and text == "Neutral":
            return False
        return text != (str(current_value).strip() if isinstance(current_value, str) else current_value)

    if isinstance(value, list):
        if len(value) == 0:
            return False
        return value != (current_value if isinstance(current_value, list) else [])

    if isinstance(value, dict):
        if len(value) == 0:
            return False
        return value != (current_value if isinstance(current_value, dict) else {})

    return value != current_value


def _filter_log_updates(parsed: dict[str, Any], current_form_state: dict[str, Any]) -> dict[str, Any]:
    has_existing_data = _has_existing_form_data(current_form_state)
    if not has_existing_data:
        return parsed

    filtered: dict[str, Any] = {}
    for key, value in parsed.items():
        if _is_meaningful_update(key, value, current_form_state.get(key), has_existing_data):
            filtered[key] = value
    return filtered


async def run_hcp_agent(user_message: str, session_id: str, current_form_state: dict[str, Any]) -> AgentResult:
    app = build_graph()

    state: AgentState = {
        "messages": [HumanMessage(content=user_message)],
        "form_data": current_form_state or {},
        "tool_called": "",
        "extracted_entities": {},
        "session_id": session_id,
    }

    result = await app.ainvoke(state)

    # Extract tool output from messages (the ToolMessage content).
    tool_called = result.get("tool_called") or ""
    tool_output_raw = None
    for m in reversed(result["messages"]):
        if m.type == "tool":
            tool_output_raw = m.content
            break

    form_updates: dict[str, Any] = {}
    suggestions: list[str] = []

    # ToolNode serializes tool output to JSON string for ToolMessage.content
    if tool_output_raw:
        import json

        try:
            parsed = json.loads(tool_output_raw)
        except Exception:
            parsed = tool_output_raw

        if tool_called in ("log_interaction", "edit_interaction") and isinstance(parsed, dict):
            form_updates = (
                _filter_log_updates(parsed, current_form_state or {})
                if tool_called == "log_interaction"
                else parsed
            )
        elif tool_called == "summarize_notes" and isinstance(parsed, str):
            form_updates = {"topics_discussed": parsed}
        elif tool_called == "suggest_followups" and isinstance(parsed, list):
            suggestions = [str(x) for x in parsed]
            form_updates = {"ai_suggestions": suggestions}
        elif tool_called == "get_hcp_profile" and isinstance(parsed, dict):
            # profile is informational; no form updates by default
            form_updates = {}

    # Build user-facing message
    assistant_text = ""
    for m in reversed(result["messages"]):
        if isinstance(m, AIMessage) and not getattr(m, "tool_calls", None):
            assistant_text = m.content
            break
    if not assistant_text:
        assistant_text = "Done."

    # If profile tool, provide some useful summary
    if tool_called == "get_hcp_profile" and tool_output_raw:
        try:
            import json

            prof = json.loads(tool_output_raw)
            if isinstance(prof, dict):
                assistant_text = (
                    f"HCP profile for {prof.get('matched_name') or prof.get('hcp_name') or 'the HCP'}: "
                    f"specialty={prof.get('specialty')}, territory={prof.get('territory')}, "
                    f"last_interaction_date={prof.get('last_interaction_date')}, "
                    f"interaction_count={prof.get('interaction_count')}."
                )
        except Exception:
            pass

    # Screenshot-style assistant phrasing
    if tool_called in ("log_interaction", "edit_interaction"):
        updated = _pretty_field_list(list(form_updates.keys()))
        if updated:
            assistant_text = (
                "Interaction logged successfully! "
                f"The details ({updated}) have been automatically populated based on your summary. "
                "Would you like me to suggest a specific follow-up action, such as scheduling a meeting?"
            )
        else:
            assistant_text = (
                "Interaction logged successfully! "
                "Would you like me to suggest a specific follow-up action, such as scheduling a meeting?"
            )
    elif tool_called == "suggest_followups" and suggestions:
        assistant_text = (
            "Here are 3 follow-up suggestions based on the discussion and outcomes. "
            "I’ve added them to “AI Suggested Follow-ups”."
        )
    elif tool_called == "summarize_notes" and form_updates.get("topics_discussed"):
        assistant_text = "I summarized your notes and updated “Topics Discussed”."

    return AgentResult(
        message=assistant_text,
        form_updates=form_updates,
        tool_called=tool_called or "none",
        suggestions=suggestions,
    )

