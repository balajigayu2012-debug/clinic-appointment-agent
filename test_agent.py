from datetime import date, timedelta
import agent, logic

def text(t): return {"role": "model", "parts": [{"text": t}]}
def fake(steps): return lambda key, history, system, tools: steps.pop(0)

day = date.today() + timedelta(1)
while day.weekday() > 4: day += timedelta(1)
con = logic.connect(":memory:")
call = {"role": "model", "parts": [{"functionCall": {"name": "propose_booking", "args": {
    "name": "Test", "phone": "9000000000", "age": 30, "department": "General Medicine", "day": str(day)}}}]}
state = {}
assert agent.reply(con, "fever", state, "k", fake([text("triage"), text("Since when?")])).startswith("[Triage Agent]")
assert agent.reply(con, "book", state, "k", fake([text("booking"), call, text("Press Confirm")])).startswith("[Booking Agent]")
assert state["pending"]["day"] == day
assert con.execute("SELECT COUNT(*) FROM appointments").fetchone()[0] == 0  # nothing booked without Confirm
assert agent.reply(con, "address", state, "k", fake([text("info"), text("Chennai")])) == "[Info Agent] Chennai"
assert len(state["history"]) == 6  # shared memory
assert "EMERGENCY" in agent.reply(con, "chest pain", state, "k", None)
print("Agent tests passed")
