

import os
import sys
from dotenv import load_dotenv

load_dotenv()

if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from langchain_core.messages import HumanMessage
from agent.graph import build_graph, initial_state


BANNER = """
╔══════════════════════════════════════════════════════╗
║         AutoStream AI Assistant                      ║
║         Powered by LLaMA 3.3 via Groq                ║
║                                                      ║
║  Ask about pricing, features, or say hi to start.    ║
║  Type 'exit' or 'quit' to end the session.           ║
╚══════════════════════════════════════════════════════╝
"""


def run():
    print(BANNER)

    graph = build_graph()
    state = initial_state()

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit", "bye"):
            print("Agent: Thanks for reaching out! Feel free to come back anytime. 👋")
            break

        # Append user message to state
        state["messages"] = state["messages"] + [HumanMessage(content=user_input)]

        # Run graph
        result = graph.invoke(state)
        state = result

        # Print last AI message
        from langchain_core.messages import AIMessage
        for msg in reversed(state["messages"]):
            if isinstance(msg, AIMessage):
                print(f"\nAgent: {msg.content}\n")
                break

        # Stop if lead was captured
        if state.get("lead_captured") or state.get("intent") == "done":
            print("Agent: Is there anything else I can help you with? 😊")
            cont = input("You: ").strip()
            if cont.lower() not in ("exit", "quit", "bye", "no", "nope", ""):
                # Reset lead flag but keep messages for context
                state["lead_captured"] = False
                state["intent"] = "inquiry"
                state["messages"] = state["messages"] + [HumanMessage(content=cont)]
                result = graph.invoke(state)
                state = result
                for msg in reversed(state["messages"]):
                    if isinstance(msg, AIMessage):
                        print(f"\nAgent: {msg.content}\n")
                        break
            break


if __name__ == "__main__":
    run()
