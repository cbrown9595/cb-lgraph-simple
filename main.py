"""Tiny LangGraph demo: an order helper. No LLM, no real database.

    START -> read --+--> status --> END
                    +--> cancel --> END
                    +--> help ----> END
"""

import re
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

# Hardcoded "database". Changes last until the program exits.
ORDERS = {
    "101": {"item": "Keyboard", "status": "processing"},
    "102": {"item": "Monitor", "status": "shipped"},
    "103": {"item": "Mouse", "status": "delivered"},
}


class State(TypedDict, total=False):
    message: str   # what the user typed
    order_id: str  # order number found in the message, or ""
    intent: str    # "status", "cancel" or "help"
    reply: str     # what we answer


# --- Nodes: each takes the state and returns only the keys it changes ---

def read(state: State) -> State:
    text = state["message"].lower()
    number = re.search(r"\d+", text)
    order_id = number.group() if number else ""

    if not order_id:
        intent = "help"
    elif "cancel" in text:
        intent = "cancel"
    else:
        intent = "status"
    return {"order_id": order_id, "intent": intent}


def status(state: State) -> State:
    order_id = state["order_id"]
    order = ORDERS.get(order_id)
    if not order:
        return {"reply": f"I can't find order {order_id}."}
    return {"reply": f"Order {order_id} ({order['item']}) is {order['status']}."}


def cancel(state: State) -> State:
    order_id = state["order_id"]
    order = ORDERS.get(order_id)
    if not order:
        return {"reply": f"I can't find order {order_id}."}
    if order["status"] != "processing":
        return {"reply": f"Order {order_id} is {order['status']}, so it can't be cancelled."}
    order["status"] = "cancelled"
    return {"reply": f"Order {order_id} ({order['item']}) is now cancelled."}


def help_user(state: State) -> State:
    return {"reply": "Give me an order number, e.g. 'where is 102?' or 'cancel 101'."}


# --- Graph ---

builder = StateGraph(State)
builder.add_node("read", read)
builder.add_node("status", status)
builder.add_node("cancel", cancel)
builder.add_node("help", help_user)

builder.add_edge(START, "read")
builder.add_conditional_edges("read", lambda s: s["intent"], ["status", "cancel", "help"])
builder.add_edge("status", END)
builder.add_edge("cancel", END)
builder.add_edge("help", END)

graph = builder.compile()


if __name__ == "__main__":
    print("Order helper. Type 'quit' to exit.")
    while True:
        try:
            message = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if message.lower() in {"quit", "exit"}:
            break
        print("Bot:", graph.invoke({"message": message})["reply"])
