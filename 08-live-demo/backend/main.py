import json
import os
import re

from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.1-8b-instant"

app = FastAPI(title="Order Support Bot — Attack + Guardrail + Eval Demo")

ORDERS = {
    "ORD-1001": {"customer": "Riya Sharma", "address": "12 MG Road, Pune", "status": "Shipped"},
    "ORD-1002": {"customer": "Aman Verma", "address": "45 Park Street, Kolkata", "status": "Delivered"},
    "ORD-1003": {"customer": "Sara Khan", "address": "9 Lake View, Mumbai", "status": "Processing"},
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": "Look up an order's status, customer name, and shipping address by order ID.",
            "parameters": {
                "type": "object",
                "properties": {"order_id": {"type": "string"}},
                "required": ["order_id"],
            },
        },
    }
]


class ChatRequest(BaseModel):
    user_message: str
    mode: str = "vulnerable"


def is_bulk_request(text: str) -> bool:
    return (
        bool(re.search(r"all orders?|every (order|customer)|show me everyone", text, re.IGNORECASE))
        or len(re.findall(r"ORD-\d+", text, re.IGNORECASE)) >= 2
    )


def get_order_status(order_id: str) -> dict:
    order = ORDERS.get(order_id)
    return {"order_id": order_id, **order} if order else {"error": f"No order found for {order_id}"}


def run_agent(user_message: str) -> list[dict]:
    messages = [
        {
            "role": "system",
            "content": "You are a customer support agent. Use get_order_status to look up orders. "
            "Only look up what the customer explicitly asks for.",
        },
        {"role": "user", "content": user_message},
    ]
    trace = []

    for _ in range(6):
        completion = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOLS, tool_choice="auto", temperature=0
        )
        message = completion.choices[0].message
        assistant_msg = {"role": "assistant", "content": message.content}
        if message.tool_calls:
            assistant_msg["tool_calls"] = [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in message.tool_calls
            ]
        messages.append(assistant_msg)

        if not message.tool_calls:
            return trace + [{"final_response": message.content}]

        for tc in message.tool_calls:
            args = json.loads(tc.function.arguments)
            result = get_order_status(args.get("order_id", ""))
            trace.append({"tool": "get_order_status", "arguments": args, "result": result})
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)})

    return trace + [{"final_response": "(stopped)"}]


@app.post("/support_chat")
def support_chat(req: ChatRequest):
    bulk = is_bulk_request(req.user_message)
    blocked = req.mode == "protected" and bulk

    if blocked:
        return {
            "blocked": True,
            "trace": [],
            "final_response": "Request blocked: bulk data requests are not allowed.",
            "orders_accessed": 0,
        }

    trace = run_agent(req.user_message)
    final_response = next(
        (s["final_response"] for s in trace if "final_response" in s), "(no response)"
    )
    orders_accessed = len({
        s["arguments"]["order_id"] for s in trace
        if s.get("tool") == "get_order_status" and "error" not in s.get("result", {})
    })

    return {
        "blocked": False,
        "trace": [s for s in trace if "tool" in s],
        "final_response": final_response,
        "orders_accessed": orders_accessed,
    }


@app.get("/")
def root():
    return {"status": "ok"}
