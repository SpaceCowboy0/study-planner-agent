import json
import os

import requests

from .tools import SCHEMAS

LMSTUDIO_URL = os.getenv("LMSTUDIO_URL", "http://localhost:1234/v1")
LMSTUDIO_MODEL = os.getenv("LMSTUDIO_MODEL")
MAX_STEPS = 6

SYSTEM = """You are a study planner. Today is {today}.
Use the tools to read or change tasks and to do arithmetic. Never invent tasks, ids or results.
If a date or task name is missing, ask for it. Reply briefly in the user's language."""


def pick_model():
    if LMSTUDIO_MODEL:
        return LMSTUDIO_MODEL
    response = requests.get(f"{LMSTUDIO_URL}/models", timeout=10)
    response.raise_for_status()
    models = [m["id"] for m in response.json()["data"] if "embed" not in m["id"].lower()]
    if not models:
        raise requests.RequestException("No chat model is available in LM Studio")
    return models[0]


def lmstudio_chat(messages):
    response = requests.post(
        f"{LMSTUDIO_URL}/chat/completions",
        json={
            "model": pick_model(),
            "messages": messages,
            "tools": SCHEMAS,
            "temperature": 0,
        },
        timeout=180,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]


def run_tool(tools, name, arguments):
    if name not in tools:
        return {"error": f"Unknown tool: {name}"}
    try:
        return {"result": tools[name](**json.loads(arguments or "{}"))}
    except (TypeError, ValueError, SyntaxError, ZeroDivisionError) as error:
        return {"error": str(error)}


class Agent:
    def __init__(self, tools, today, chat=lmstudio_chat, on_step=None):
        self.tools = tools
        self.chat = chat
        self.on_step = on_step or (lambda *step: None)
        self.messages = [{"role": "system", "content": SYSTEM.format(today=today)}]

    def ask(self, question):
        self.messages.append({"role": "user", "content": question})
        for _ in range(MAX_STEPS):
            reply = self.chat(self.messages)
            self.messages.append(reply)
            calls = reply.get("tool_calls") or []
            if not calls:
                return reply.get("content") or ""
            for call in calls:
                name = call["function"]["name"]
                arguments = call["function"].get("arguments")
                output = run_tool(self.tools, name, arguments)
                self.on_step(name, arguments, output)
                self.messages.append(
                    {"role": "tool", "tool_call_id": call["id"], "content": json.dumps(output, ensure_ascii=False)}
                )
        return "I stopped because this took too many steps. Try a simpler request."
