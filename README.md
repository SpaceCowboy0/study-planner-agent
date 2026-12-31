# Study Planner Agent

A small AI agent that manages study tasks. A local language model decides which tool to call, reads the result, and repeats until it can answer. It is written in plain Python, without an agent framework, to show how the loop works.

## How it works

1. The user's message and the tool descriptions are sent to a local model through LM Studio.
2. If the model asks for a tool, the agent runs it and sends the result back.
3. Tool errors, such as a wrong date or an unknown id, are returned to the model so it can correct itself.
4. The loop ends when the model answers, or after 6 steps.

| Tool | What it does |
|---|---|
| `add_task` | Saves a task and its due date in SQLite |
| `list_tasks` | Lists open tasks with the days left |
| `complete_task` | Marks a task as done |
| `calculate` | Does safe arithmetic without `eval` |

## Run it

1. In [LM Studio](https://lmstudio.ai), download and load a chat model that supports tool use, such as Qwen2.5 7B Instruct. Then start the local server from the Developer tab.
2. Run:

```bash
pip install -r requirements.txt
python main.py
```

The agent uses the first chat model that LM Studio lists. To choose another one, set `LMSTUDIO_MODEL` to its identifier.

Try: `Add "Revise CNNs" due 2027-01-15, then show my tasks`

## Tests

```bash
python -m pytest
```

The tests use scripted model replies, so they check the agent loop and the tools, not the quality of the model's decisions.

## Limitations

- A small local model can pick the wrong tool or misread a date. Every tool call is printed so you can check it.
