from datetime import date

import requests

from agent.core import Agent
from agent.tools import Planner, build_tools


def show_step(name, arguments, output):
    print(f"  [tool] {name}({arguments}) -> {output}")


def main():
    agent = Agent(build_tools(Planner()), date.today().isoformat(), on_step=show_step)
    print("Study Planner Agent. Type 'exit' to quit.")
    while (question := input("\nYou: ").strip()).lower() != "exit":
        if not question:
            continue
        try:
            print("Agent:", agent.ask(question))
        except requests.RequestException as error:
            print("LM Studio request failed. Is the local server running with a model loaded?", error)


if __name__ == "__main__":
    main()
