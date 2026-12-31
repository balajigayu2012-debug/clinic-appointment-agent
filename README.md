# Clinic Appointment Assistant (demo project)

A multi-agent clinic front desk built with Python, LangGraph, Google Gemini, Streamlit and SQLite.
Built with AI assistance. **Demo only: do not enter real patient details.**

## Flow
    Message -> Emergency rules -> Supervisor Agent
                                   |- Triage Agent  (symptoms -> department)
                                   |- Booking Agent (tools -> patient presses Confirm)
                                   |- Info Agent    (doctors, fees, address)
    API failure or no key -> keyword chatbot

## Run (Windows PowerShell)
    python -m venv venv
    .\venv\Scripts\python.exe -m pip install -r requirements.txt
    Copy-Item .env.example .env        # then fill it in
    .\venv\Scripts\python.exe test_logic.py
    .\venv\Scripts\python.exe test_agent.py
    .\venv\Scripts\python.exe check_gemini.py
    .\venv\Scripts\python.exe -m streamlit run app.py
    .\venv\Scripts\python.exe eval.py  # routing accuracy on 30 samples

## Deploy (Streamlit Community Cloud)
Push to GitHub without `.env` or `clinic.db`, create an app with main file `app.py`, and add to Secrets:

    GOOGLE_API_KEY = "..."
    ADMIN_PASSWORD = "..."
    CLINIC_PHONE = "91..."

## Limitations
- SQLite data can be lost on restart or redeploy.
- No patient login. Chat text is sent to Google Gemini.
- Symptoms told in chat are not saved with the booking.
- Same-day booking does not check the doctor's closing time.
- Emergency detection and triage are not medically validated.
