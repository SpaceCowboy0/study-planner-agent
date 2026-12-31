import json
from datetime import date

import pytest

from agent.core import MAX_STEPS, Agent
from agent.tools import SCHEMAS, Planner, build_tools, calculate

TODAY = date(2027, 1, 10)


@pytest.fixture
def tools():
    return build_tools(Planner(":memory:", today=lambda: TODAY))


def call(name, **arguments):
    function = {"name": name, "arguments": json.dumps(arguments)}
    return {"role": "assistant", "content": "", "tool_calls": [{"id": "1", "type": "function", "function": function}]}


def scripted(*replies):
    replies = iter(replies)
    return lambda messages: next(replies)


def test_calculate():
    assert calculate("(3 + 4) * -2") == -14


@pytest.mark.parametrize("bad", ["__import__('os')", "2 ** 999", "'a' * 5", "True + 1"])
def test_calculate_rejects_code(bad):
    with pytest.raises(ValueError):
        calculate(bad)


def test_task_lifecycle(tools):
    task = tools["add_task"]("Revise CNNs", "2027-01-15")
    assert tools["list_tasks"]()[0]["days_left"] == 5
    tools["complete_task"](task["id"])
    assert tools["list_tasks"]() == []


def test_schemas_match_tools(tools):
    assert {s["function"]["name"] for s in SCHEMAS} == set(tools)


def test_agent_calls_tool_then_answers(tools):
    steps = []
    chat = scripted(call("add_task", title="Quiz", due="2027-01-12"), {"role": "assistant", "content": "Saved."})
    agent = Agent(tools, TODAY, chat=chat, on_step=lambda *step: steps.append(step))
    assert agent.ask("Add a quiz on Jan 12") == "Saved."
    assert steps[0][0] == "add_task"
    assert tools["list_tasks"]()[0]["title"] == "Quiz"


@pytest.mark.parametrize(
    "bad_call",
    [
        call("delete_everything"),
        call("add_task", title="No date"),
        call("add_task", title="Bad date", due="tomorrow"),
        call("complete_task", task_id=99),
        call("calculate", expression="1 / 0"),
        {"role": "assistant", "tool_calls": [{"id": "1", "function": {"name": "list_tasks", "arguments": "{bad"}}]},
    ],
)
def test_tool_errors_go_back_to_the_model(tools, bad_call):
    agent = Agent(tools, TODAY, chat=scripted(bad_call, {"role": "assistant", "content": "Sorry."}))
    assert agent.ask("x") == "Sorry."
    tool_message = next(m for m in agent.messages if m["role"] == "tool")
    assert "error" in json.loads(tool_message["content"])


def test_agent_stops_after_max_steps(tools):
    calls = []

    def chat(messages):
        calls.append(1)
        return call("list_tasks")

    assert "too many steps" in Agent(tools, TODAY, chat=chat).ask("loop")
    assert len(calls) == MAX_STEPS
