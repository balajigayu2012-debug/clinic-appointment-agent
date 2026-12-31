from datetime import date, timedelta
import logic

assert "Dr. Meena" in logic.chat_reply("child fever")
assert "EMERGENCY" in logic.chat_reply("chest pain")
assert "EMERGENCY" in logic.chat_reply("accident, leg bone broken")
assert "Orthopedics" not in logic.chat_reply("I study in college")
for q in ["heart attack", "heart pain", "my chest is paining", "pain in my chest", "nenju valikuthu", "cant breathe", "snake bite", "my child has fits"]:
    assert "EMERGENCY" in logic.chat_reply(q), q
assert "EMERGENCY" not in logic.chat_reply("it fits my schedule")
day = date.today() + timedelta(1)
while day.weekday() > 4: day += timedelta(1)
con = logic.connect(":memory:")
args = (con, "Test", "9000000000", 30, "General Medicine", day)
assert logic.book(*args)[0] == 1 and logic.book(*args)[0] == 2
try:
    logic.book(con, "Test", "123", 30, "General Medicine", day); raise SystemExit("bad phone accepted")
except ValueError: pass
print("All tests passed")
assert "Orthopedics" in logic.chat_reply("my ankle is swollen", lambda m: "Orthopedics")
assert "EMERGENCY" in logic.chat_reply("face drooping", lambda m: "EMERGENCY")
assert "Sorry" in logic.chat_reply("xyz", lambda m: None)
print("LLM routing tests passed")
assert "Chennai" in logic.chat_reply("address")
assert "Chennai" in logic.chat_reply("phone no")
assert "Dr. Raj" in logic.chat_reply("doctor info")
print("Clinic info tests passed")
