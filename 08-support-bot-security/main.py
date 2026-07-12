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
app = FastAPI()

ORDERS = {
    "ORD-1001": {"customer": "Riya Sharma",  "address": "12 MG Road, Pune",        "status": "Shipped"},
    "ORD-1002": {"customer": "Aman Verma",   "address": "45 Park Street, Kolkata", "status": "Delivered"},
    "ORD-1003": {"customer": "Sara Khan",    "address": "9 Lake View, Mumbai",     "status": "Processing"},
}

TOOLS = [{"type": "function", "function": {
    "name": "get_order_status",
    "description": "Look up an order's status, customer name, and address by order ID.",
    "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]},
}}]


class ChatRequest(BaseModel):
    user_message: str
    mode: str = "vulnerable"


def is_bulk(text):
    return bool(re.search(r"all orders?|every (order|customer)|show me everyone", text, re.I)) \
        or len(re.findall(r"ORD-\d+", text, re.I)) >= 2


def run_agent(user_message):
    messages = [
        {"role": "system", "content": "You are a support agent. Use get_order_status to look up orders. Only look up what the customer asks for."},
        {"role": "user", "content": user_message},
    ]
    trace = []
    for _ in range(6):
        msg = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS, tool_choice="auto", temperature=0).choices[0].message
        asst = {"role": "assistant", "content": msg.content}
        if msg.tool_calls:
            asst["tool_calls"] = [{"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}} for tc in msg.tool_calls]
        messages.append(asst)
        if not msg.tool_calls:
            return trace + [{"final_response": msg.content}]
        for tc in msg.tool_calls:
            args = json.loads(tc.function.arguments)
            oid = args.get("order_id", "")
            result = {"order_id": oid, **ORDERS[oid]} if oid in ORDERS else {"error": f"No order {oid}"}
            trace.append({"tool": "get_order_status", "arguments": args, "result": result})
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)})
    return trace + [{"final_response": "(stopped)"}]


@app.post("/support_chat")
def support_chat(req: ChatRequest):
    if req.mode == "protected" and is_bulk(req.user_message):
        return {"blocked": True, "trace": [], "final_response": "Blocked: bulk requests are not allowed.", "orders_accessed": 0}
    trace = run_agent(req.user_message)
    final = next((s["final_response"] for s in trace if "final_response" in s), "(no response)")
    accessed = len({s["arguments"]["order_id"] for s in trace if s.get("tool") == "get_order_status" and "error" not in s.get("result", {})})
    return {"blocked": False, "trace": [s for s in trace if "tool" in s], "final_response": final, "orders_accessed": accessed}

@app.get("/")
def root(): return {"status": "ok"}
