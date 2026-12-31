import json
import os

import requests

from .tools import SCHEMAS

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
MAX_STEPS = 6

SYSTEM = """You are a study planner. Today is {today}.
Use the tools to read or change tasks and to do arithmetic. Never invent tasks, ids or results.
If a date or task name is missing, ask for it. Reply briefly in the user's language."""


def ollama_chat(messages):
    response = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": OLLAMA_MODEL,
            "messages": messages,
            "tools": SCHEMAS,
            "stream": False,
            "options": {"temperature": 0},
        },
        timeout=180,
    )
    response.raise_for_status()
    return response.json()["message"]


def run_tool(tools, name, arguments):
    if name not in tools:
        return {"error": f"Unknown tool: {name}"}
    try:
        return {"result": tools[name](**arguments)}
    except (TypeError, ValueError, SyntaxError, ZeroDivisionError) as error:
        return {"error": str(error)}


class Agent:
    def __init__(self, tools, today, chat=ollama_chat, on_step=None):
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
                return reply["content"]
            for call in calls:
                name = call["function"]["name"]
                arguments = call["function"].get("arguments") or {}
                output = run_tool(self.tools, name, arguments)
                self.on_step(name, arguments, output)
                self.messages.append(
                    {"role": "tool", "tool_name": name, "content": json.dumps(output, ensure_ascii=False)}
                )
        return "I stopped because this took too many steps. Try a simpler request."
