import os, urllib.parse
from datetime import date
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
import agent
import logic

load_dotenv()

def setting(name):
    if os.getenv(name):  # local .env, Docker, cloud root secrets
        return os.getenv(name)
    try:
        return st.secrets.get(name)
    except Exception:
        return None

st.set_page_config(page_title="Sri Balaji Hospital", layout="wide")
con = logic.connect()
page = st.sidebar.radio("Menu", ["Home", "Chat", "Book", "Doctors", "Admin"])
st.title("Sri Balaji Hospital")
st.error("Emergency? Call 108")
st.warning("Demo project. Do not enter real patient details.")

if page == "Home":
    st.subheader("Care Today... Healthier Tomorrow...")
    if os.path.exists("doctor.png"):
        st.image("doctor.png", width=700)
    for col, label in zip(st.columns(4), ["Specialist Doctors", "24/7 Emergency", "Ambulance", "Pharmacy"]):
        col.info(label)
    st.subheader("Doctors today")
    for n, d in logic.DOCTORS.items():
        leave = con.execute("SELECT 1 FROM on_leave WHERE doctor=? AND day=?", (n, str(date.today()))).fetchone()
        if leave:
            st.warning(f"{n}: on leave today")
        elif date.today().weekday() in d["days"]:
            st.success(f"{n}: {d['time']}")
        else:
            st.info(f"{n}: not consulting today")
    phone = setting("CLINIC_PHONE")
    if phone:
        st.link_button("Chat on WhatsApp", f"https://wa.me/{phone}")

elif page == "Chat":
    key = setting("GOOGLE_API_KEY")
    if key:
        st.caption("Messages go to Google Gemini. Use dummy data only.")
    state = st.session_state.setdefault("agent", {})
    msgs = st.session_state.setdefault("msgs", [])
    text = st.chat_input("e.g. Book Dr. Kumar tomorrow")
    if text:
        msgs += [("user", text), ("assistant", agent.reply(con, text, state, key))]
    for role, m in msgs:
        st.chat_message(role).markdown(m.replace("\n", "  \n"))  # raw HTML stays disabled
    p = state.get("pending")
    if p:
        st.info(f"{p['name']} | {p['phone']} | {p['department']} | {p['day']}")
        if st.button("Confirm booking"):
            try:
                token, doctor = logic.book(con, p["name"], p["phone"], int(p["age"]), p["department"], p["day"])
                msgs.append(("assistant", f"Booked. Token {token} with {doctor} on {p['day']}"))
            except ValueError as e:
                msgs.append(("assistant", str(e)))
            del state["pending"]
            st.rerun()

elif page == "Book":
    name = st.text_input("Patient name")
    phone = st.text_input("Mobile (10 digits)")
    age = st.number_input("Age", 0, 120, 30)
    dept = st.selectbox("Department", list(logic.DEPARTMENTS))
    d = logic.DOCTORS[logic.DEPARTMENTS[dept]]
    st.info(f"{logic.DEPARTMENTS[dept]} | {d['time']} | Rs. {d['fee']}")
    day = st.date_input("Date", min_value=date.today())
    problem = st.text_area("Problem")
    if st.button("Confirm booking"):
        try:
            token, doctor = logic.book(con, name, phone, age, dept, day, problem)
            st.success(f"Booked. Token {token} with {doctor} on {day}")
            msg = urllib.parse.quote(logic.confirmation(name, doctor, token, day))
            st.link_button("Send to my WhatsApp", f"https://wa.me/91{phone}?text={msg}")
        except ValueError as e:
            st.warning(str(e))

elif page == "Doctors":
    for n, d in logic.DOCTORS.items():
        col, info = st.columns([1, 3])
        img = f"doctor_{n.split()[1].lower()}.png"
        if os.path.exists(img):
            col.image(img, use_column_width=True)
        info.subheader(n)
        info.write(f"{d['time']} | Rs. {d['fee']}")

else:
    pwd = setting("ADMIN_PASSWORD")
    if not pwd or st.text_input("Admin password", type="password") != pwd:
        st.info("Staff only. Enter the admin password.")
        st.stop()
    doc = st.selectbox("Doctor", list(logic.DOCTORS))
    day = st.date_input("Leave date")
    if st.button("Mark leave"):
        with con:
            con.execute("INSERT OR IGNORE INTO on_leave VALUES(?,?)", (doc, str(day)))
        st.success("Saved")
    st.write("Leave list")
    st.dataframe(pd.read_sql("SELECT * FROM on_leave ORDER BY day", con))
    df = pd.read_sql("SELECT * FROM appointments ORDER BY day, doctor, token", con)
    st.dataframe(df)
    st.download_button("Download CSV", df.to_csv(index=False), "appointments.csv")