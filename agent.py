"""Multi-agent chat: a supervisor routes to triage, booking or info agents."""
import json, urllib.request
from datetime import date
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
import logic

URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"

def tool(name, desc, fields):
    return {"name": name, "description": desc, "parameters": {
        "type": "OBJECT", "required": list(fields),
        "properties": {k: {"type": t, "description": d} for k, (t, d) in fields.items()}}}

DEPT = ("STRING", "One of: " + ", ".join(logic.DEPARTMENTS))
DAY = ("STRING", "YYYY-MM-DD")
TOOLS = [
    tool("check_availability", "Check whether the department's doctor consults on a date.",
         {"department": DEPT, "day": DAY}),
    tool("propose_booking", "Prepare a booking. The patient must then press Confirm.",
         {"name": ("STRING", "Patient name"), "phone": ("STRING", "10 digits"),
          "age": ("INTEGER", "Age"), "department": DEPT, "day": DAY}),
]

def run_tool(con, name, args, state):
    dept = args.get("department")
    if dept not in logic.DEPARTMENTS:
        return {"error": "Unknown department"}
    doctor = logic.DEPARTMENTS[dept]
    info = logic.DOCTORS[doctor]
    try:
        day = date.fromisoformat(args.get("day", ""))
    except ValueError:
        return {"error": "Date must be YYYY-MM-DD"}
    leave = con.execute("SELECT 1 FROM on_leave WHERE doctor=? AND day=?", (doctor, str(day))).fetchone()
    ok = day >= date.today() and day.weekday() in info["days"] and not leave
    result = {"doctor": doctor, "available": ok, "timings": info["time"], "fee": info["fee"]}
    result["date"] = f"{day:%A %d-%m-%Y}"
    if name == "propose_booking" and ok:
        state["pending"] = {**args, "day": day}
        result["status"] = "NOT BOOKED YET. Ask the patient to press Confirm."
    return result

BASE = ("You work at Sri Balaji Hospital, Chennai. Reply in the patient's language (English, Tamil or "
        "Tanglish), briefly. Never diagnose or suggest medicine. If it may be life-threatening, tell them "
        "to call 108. For fights or feeling unsafe at home, be kind and give women helpline 181 and "
        "emergency 112. ")

BASE += "This overrides any language instruction above: always reply only in English. "

AGENTS = {  # name: (instructions, tools)
    "triage": ("You are the Triage Agent. Ask about symptoms, pick the department yourself and offer "
               "to book.", []),
    "booking": ("You are the Booking Agent. Use the tools to check availability and prepare a booking. "
                "Ask for missing details, never invent them.", TOOLS),
    "info": ("You are the Info Agent. Answer about doctors, timings, fees and address only from the "
             "facts given.", []),
}

ROUTER = ("You are the Supervisor Agent. Read the conversation and pick who handles the last message. "
          "Reply with one word only: triage (symptoms), booking (appointment, date, patient details) "
          "or info (anything else).")

def call_gemini(key, contents, system="Reply briefly.", tools=()):
    facts = f" Today is {date.today():%A %Y-%m-%d}. Doctors: {logic.DOCTORS}. Departments: {logic.DEPARTMENTS}."
    body = {"systemInstruction": {"parts": [{"text": system + facts}]}, "contents": contents}
    if tools:
        body["tools"] = [{"functionDeclarations": list(tools)}]
    req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["candidates"][0]["content"]

def text_of(content):
    return "".join(p.get("text", "") for p in content["parts"]).strip()

class Turn(TypedDict):
    history: list
    route: str
    answer: str

def build_graph(con, state, key, model):
    """LangGraph: supervisor node -> one specialist agent node -> end."""
    def supervisor(turn):
        route = text_of(model(key, turn["history"], ROUTER, [])).lower()
        return {"route": next((n for n in AGENTS if n in route), "info")}

    def specialist(name):
        instructions, tools = AGENTS[name]
        def node(turn):
            history = list(turn["history"])
            for _ in range(4):  # think, call tool, read result
                content = model(key, history, BASE + instructions, tools)
                history.append(content)  # keep parts unchanged (thought signatures)
                calls = [p["functionCall"] for p in content["parts"] if "functionCall" in p]
                if not calls:
                    return {"answer": text_of(content)}
                results = []
                for c in calls:
                    res = {"name": c["name"], "response": run_tool(con, c["name"], c.get("args", {}), state)}
                    if "id" in c:
                        res["id"] = c["id"]
                    results.append({"functionResponse": res})
                history.append({"role": "user", "parts": results})
            raise RuntimeError("Too many tool calls")
        return node

    graph = StateGraph(Turn)
    graph.add_node("supervisor", supervisor)
    for name in AGENTS:
        graph.add_node(name, specialist(name))
        graph.add_edge(name, END)
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges("supervisor", lambda turn: turn["route"], list(AGENTS))
    return graph.compile()

def reply(con, message, state, key, model=call_gemini):
    if logic.has(message.lower(), logic.EMERGENCY):  # rules first, no LLM
        return logic.EMERGENCY_REPLY
    if not key:
        return logic.chat_reply(message)
    past = state.get("history", [])
    turn = {"role": "user", "parts": [{"text": message}]}
    state.pop("pending", None)
    try:
        out = build_graph(con, state, key, model).invoke({"history": past + [turn]})
        # all agents share the plain conversation as memory
        state["history"] = past + [turn, {"role": "model", "parts": [{"text": out["answer"]}]}]
        return f"[{out['route'].title()} Agent] {out['answer']}"
    except Exception as e:
        print("Gemini error:", e)
    return logic.chat_reply(message)