import ast
import operator
import sqlite3
from datetime import date

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def calculate(expression):
    def evaluate(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](evaluate(node.left), evaluate(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](evaluate(node.operand))
        raise ValueError("Only numbers and + - * / are allowed")

    return evaluate(ast.parse(expression, mode="eval").body)


class Planner:
    def __init__(self, path="planner.db", today=date.today):
        self.today = today
        self.db = sqlite3.connect(path)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS tasks "
            "(id INTEGER PRIMARY KEY, title TEXT NOT NULL, due TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0)"
        )

    def add_task(self, title, due):
        due = date.fromisoformat(due).isoformat()
        with self.db:
            task_id = self.db.execute("INSERT INTO tasks (title, due) VALUES (?, ?)", (title, due)).lastrowid
        return {"id": task_id, "title": title, "due": due}

    def list_tasks(self):
        rows = self.db.execute("SELECT id, title, due FROM tasks WHERE done = 0 ORDER BY due").fetchall()
        return [
            {"id": i, "title": title, "due": due, "days_left": (date.fromisoformat(due) - self.today()).days}
            for i, title, due in rows
        ]

    def complete_task(self, task_id):
        with self.db:
            changed = self.db.execute("UPDATE tasks SET done = 1 WHERE id = ? AND done = 0", (int(task_id),)).rowcount
        if not changed:
            raise ValueError(f"No open task with id {task_id}")
        return {"completed": int(task_id)}


def schema(name, description, **parameters):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {key: {"type": kind, "description": text} for key, (kind, text) in parameters.items()},
                "required": list(parameters),
            },
        },
    }


SCHEMAS = [
    schema("add_task", "Save a study task", title=("string", "Task name"), due=("string", "Due date, YYYY-MM-DD")),
    schema("list_tasks", "List open tasks with the days left for each one"),
    schema("complete_task", "Mark a task as done", task_id=("integer", "Task id from list_tasks")),
    schema("calculate", "Do arithmetic with + - * /", expression=("string", "For example (3 + 4) * 2")),
]


def build_tools(planner):
    return {
        "add_task": planner.add_task,
        "list_tasks": planner.list_tasks,
        "complete_task": planner.complete_task,
        "calculate": calculate,
    }
