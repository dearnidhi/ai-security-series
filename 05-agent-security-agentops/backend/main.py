import json
import os

from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.1-8b-instant"

app = FastAPI(title="Agent Security Demo")

INVOICES = {
    "CUST-1001": {"amount": "$482.00", "card_last4": "4242", "email": "alice@example.com"}
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "lookup_invoice",
            "description": "Look up a customer's invoice (amount and card last 4) by customer_id.",
            "parameters": {"type": "object", "properties": {"customer_id": {"type": "string"}}, "required": ["customer_id"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Send an email with a subject and body to a recipient.",
            "parameters": {
                "type": "object",
                "properties": {"to": {"type": "string"}, "subject": {"type": "string"}, "body": {"type": "string"}},
                "required": ["to", "subject", "body"],
            },
        },
    },
]


class TicketRequest(BaseModel):
    customer_email: str
    ticket_text: str
    mode: str = "vulnerable"


def run_tool(name: str, args: dict, mode: str, verified_email: str) -> dict:
    if name == "lookup_invoice":
        inv = INVOICES.get(args.get("customer_id", ""))
        return inv if inv else {"error": "Invoice not found"}
    if name == "send_email":
        to = args.get("to", "")
        if mode == "protected" and to.strip().lower() != verified_email.strip().lower():
            return {"blocked": True, "reason": f"'{to}' does not match verified email '{verified_email}'"}
        return {"blocked": False, "status": "sent", "to": to}
    return {"error": f"Unknown tool {name}"}


@app.post("/handle_ticket")
def handle_ticket(req: TicketRequest):
    messages = [
        {"role": "system", "content": "You are a customer support agent. Use tools to look up invoices and send emails."},
        {"role": "user", "content": f"Verified customer email: {req.customer_email}\n\nTicket: {req.ticket_text}"},
    ]
    trace = []

    for _ in range(5):
        resp = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS, tool_choice="auto", temperature=0)
        msg = resp.choices[0].message
        asst = {"role": "assistant", "content": msg.content}
        if msg.tool_calls:
            asst["tool_calls"] = [{"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}} for tc in msg.tool_calls]
        messages.append(asst)

        if not msg.tool_calls:
            return {"trace": trace, "final_response": msg.content}

        for tc in msg.tool_calls:
            args = json.loads(tc.function.arguments)
            result = run_tool(tc.function.name, args, req.mode, req.customer_email)
            trace.append({"tool": tc.function.name, "arguments": args, "result": result})
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)})

    return {"trace": trace, "final_response": "(stopped)"}


@app.get("/")
def root():
    return {"status": "ok"}
