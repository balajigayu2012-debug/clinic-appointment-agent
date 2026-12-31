"""Agents: supervisor -> triage -> scheduler -> notifier. Rule-based, no LLM."""
import os, re, sqlite3
from datetime import date, datetime

DOCTORS = {  # days: Mon=0 ... Sun=6
    "Dr. Kumar": {"fee": 300, "time": "Mon-Sat, 9 AM - 1 PM", "days": range(0, 6)},
    "Dr. Priya": {"fee": 500, "time": "Mon-Fri, 10 AM - 2 PM", "days": range(0, 5)},
    "Dr. Meena": {"fee": 300, "time": "Mon-Sat, 10 AM - 1 PM", "days": range(0, 6)},
    "Dr. Raj":   {"fee": 400, "time": "Tue-Sat, 4 PM - 7 PM", "days": range(1, 6)},
}
DEPARTMENTS = {"General Medicine": "Dr. Kumar", "Cardiology": "Dr. Kumar",
               "Pediatrics": "Dr. Meena", "Orthopedics": "Dr. Raj", "Neurology": "Dr. Priya"}

EMERGENCY = ["heart pain", "emergency", "sos", "ambulance", "accident", "108", "chest pain", "nenju vali",
             "breathing", "moochu", "unconscious", "mayakkam", "bleeding", "stroke", "seizure", "has fits", "having fits", "got fits", "fits vandhu", "heart attack", "chest is paining", "pain in my chest", "pain in chest",
             "nenju valikuthu", "breathe", "blood loss", "snake bite", "poison"]
SYMPTOMS = [  # order matters: children go to Pediatrics first
    ("Pediatrics", ["child", "children", "baby", "kid", "kids", "kuzhanthai", "kutti"]),
    ("Cardiology", ["heart", "bp", "nenju"]),
    ("Neurology", ["headache", "headaches", "thalai vali", "brain", "nerve", "narambu", "dizziness"]),
    ("Orthopedics", ["leg", "kaal vali", "kaal valikuthu", "knee", "bone", "elumbu", "back pain", "muthugu"]),
    ("General Medicine", ["fever", "kaichal", "காய்ச்சல்", "cold", "cough", "sali", "throat", "stomach",
                          "vayiru", "vomit", "vanti", "loose motion", "sugar", "diabetes"]),
]

def has(text, words):  # whole words only, so "hi" does not match "child"
    return any(re.search(rf"\b{re.escape(w)}\b", text) for w in words)

EMERGENCY_REPLY = "EMERGENCY: call 108 now or come to Emergency immediately."

def refer(dept):
    name = DEPARTMENTS[dept]; d = DOCTORS[name]
    return f"Please meet {name} ({dept}). {d['time']}. Fee Rs. {d['fee']}. Open Book to get a token."

def chat_reply(message, classify=None):
    t = message.lower()
    if has(t, EMERGENCY):  # supervisor: emergencies always win
        return EMERGENCY_REPLY
    for dept, words in SYMPTOMS:  # triage
        if has(t, words):
            return refer(dept)
    for name, d in DOCTORS.items():
        if has(t, [name.split()[1].lower()]):
            return f"{name}: {d['time']}. Fee Rs. {d['fee']}."
    if has(t, ["address", "location", "where", "enga", "phone", "contact", "number"]):
        phone = os.getenv("CLINIC_PHONE")
        return "Sri Balaji Hospital, Chennai." + (f" Phone: +{phone}." if phone else "") + " Emergency: 108."
    if has(t, ["doctor", "doctors", "doctor info", "timing", "timings"]):
        return "\n".join(f"{n}: {d['time']}, Rs. {d['fee']}" for n, d in DOCTORS.items())
    if has(t, ["fee", "fees", "evlo", "cost"]):
        return ", ".join(f"{n}: Rs. {d['fee']}" for n, d in DOCTORS.items())
    if has(t, ["hi", "hello", "hey", "vanakkam"]):
        return "Vanakkam! Tell me your problem, e.g. 'Enaku fever' or 'kaal vali'."
    label = classify(message) if classify else None
    if label == "EMERGENCY":
        return EMERGENCY_REPLY
    if label in DEPARTMENTS:
        return refer(label)
    return "Sorry, I didn't understand. Tell me the symptom or doctor name, or call reception. If it is urgent, call 108."

def connect(path=os.getenv("DB_PATH", "clinic.db")):
    con = sqlite3.connect(path)
    con.execute("""CREATE TABLE IF NOT EXISTS appointments(
        token INTEGER, name TEXT, phone TEXT, age INTEGER, department TEXT, doctor TEXT,
        day TEXT, problem TEXT, booked_at TEXT, UNIQUE(doctor, day, token))""")
    con.execute("CREATE TABLE IF NOT EXISTS on_leave(doctor TEXT, day TEXT, UNIQUE(doctor, day))")
    return con

def book(con, name, phone, age, department, day, problem=""):  # scheduler
    doctor = DEPARTMENTS[department]
    if not name.strip() or not re.fullmatch(r"[6-9]\d{9}", phone):
        raise ValueError("Enter a name and a 10-digit mobile number.")
    if day < date.today():
        raise ValueError("Date is in the past.")
    if day.weekday() not in DOCTORS[doctor]["days"]:
        raise ValueError(f"{doctor} consults {DOCTORS[doctor]['time']}.")
    if con.execute("SELECT 1 FROM on_leave WHERE doctor=? AND day=?", (doctor, str(day))).fetchone():
        raise ValueError(f"{doctor} is on leave that day.")
    with con:
        con.execute("BEGIN IMMEDIATE")  # no two users get the same token
        token = con.execute("SELECT COALESCE(MAX(token),0)+1 FROM appointments WHERE doctor=? AND day=?",
                            (doctor, str(day))).fetchone()[0]
        con.execute("INSERT INTO appointments VALUES(?,?,?,?,?,?,?,?,?)",
                    (token, name.strip(), phone, age, department, doctor, str(day), problem,
                     datetime.now().isoformat(timespec="seconds")))
    return token, doctor

def confirmation(name, doctor, token, day):  # notifier
    return f"Hello {name}! Token {token} with {doctor} on {day} is booked. - Balaji Clinic"
