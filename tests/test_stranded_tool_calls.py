"""A run that dies inside the 'tools' node must not poison the thread's next turn."""

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

from api_routers import runs

CRASH = {"on": True}


def _agent(state):
    last = state["messages"][-1]
    if isinstance(last, HumanMessage) and "calc" in last.content:
        return {"messages": [AIMessage(content="", tool_calls=[{"id": "t1", "name": "calculator", "args": {}}])]}
    return {"messages": [AIMessage(content="ok")]}


def _tools(state):
    if CRASH["on"]:
        raise RuntimeError("worker died mid tool call")
    return {"messages": [ToolMessage(content="4", tool_call_id="t1")]}


def _graph():
    g = StateGraph(MessagesState)
    g.add_node("inner_agent", _agent)
    g.add_node("tools", _tools)
    g.add_edge(START, "inner_agent")
    g.add_conditional_edges(
        "inner_agent", lambda s: "tools" if s["messages"][-1].tool_calls else END, {"tools": "tools", END: END}
    )
    g.add_edge("tools", "inner_agent")
    return g.compile(checkpointer=MemorySaver())


def _unanswered(messages):
    answered = {m.tool_call_id for m in messages if isinstance(m, ToolMessage)}
    return [tc["id"] for m in messages if isinstance(m, AIMessage) for tc in m.tool_calls if tc["id"] not in answered]


@pytest.mark.asyncio
async def test_next_turn_after_tools_crash_has_no_unanswered_tool_call():
    app, cfg = _graph(), {"configurable": {"thread_id": "t"}}
    CRASH["on"] = True
    with pytest.raises(RuntimeError):
        await app.ainvoke({"messages": [HumanMessage("calc 2+2")]}, cfg)
    assert (await app.aget_state(cfg)).next == ("tools",)

    closed = await runs.answer_stranded_tool_calls(app, cfg)
    assert closed == 1

    CRASH["on"] = False
    out = await app.ainvoke({"messages": [HumanMessage("hello")]}, cfg)
    assert _unanswered(out["messages"]) == []
    assert out["messages"][-1].content == "ok"


@pytest.mark.asyncio
async def test_healthy_thread_is_left_alone():
    app, cfg = _graph(), {"configurable": {"thread_id": "h"}}
    CRASH["on"] = False
    await app.ainvoke({"messages": [HumanMessage("calc 2+2")]}, cfg)
    assert await runs.answer_stranded_tool_calls(app, cfg) == 0
    assert await runs.answer_stranded_tool_calls(app, {"configurable": {"thread_id": "new"}}) == 0
