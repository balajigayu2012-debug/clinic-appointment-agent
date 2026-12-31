"""Accuracy check: emergency rules and supervisor routing on 30 sample messages."""
import os, time
from dotenv import load_dotenv
import agent, logic

CASES = {
    "emergency": ["chest pain", "I cannot breathe", "heart attack", "snake bite", "nenju valikuthu",
                  "my father is unconscious", "road accident", "my child has fits"],
    "triage": ["I have a fever", "enaku thalai vali", "my knee is hurting", "child has a cough",
               "vayiru vali irukku", "I feel dizzy since morning", "kaal valikuthu", "throat pain"],
    "booking": ["I want to see Dr. Kumar tomorrow", "naalaikku token venum", "book an appointment",
                "can I get a slot on Monday", "appointment podunga", "name Test, age 30, book for Friday",
                "Dr. Raj kitta paakanum"],
    "info": ["what are the fees?", "clinic address", "phone number enna", "Dr. Priya timings?",
             "which doctors are there?", "fees evlo", "hello"],
}

def predict(message, key):
    if logic.has(message.lower(), logic.EMERGENCY):
        return "emergency"
    turn = [{"role": "user", "parts": [{"text": message}]}]
    route = agent.text_of(agent.call_gemini(key, turn, agent.ROUTER, [])).lower()
    time.sleep(5)  # stay under free-tier rate limits
    return next((n for n in agent.AGENTS if n in route), "info")

def evaluate(key, predict=predict):
    total = correct = 0
    for label, messages in CASES.items():
        results = [(m, predict(m, key)) for m in messages]
        hits = sum(got == label for _, got in results)
        print(f"{label}: {hits}/{len(messages)}")
        for m, got in results:
            if got != label:
                print(f"   wrong: {m!r} -> {got}")
        total += len(messages); correct += hits
    print(f"Accuracy: {correct}/{total} = {correct / total:.0%}")

if __name__ == "__main__":
    load_dotenv()
    key = os.getenv("GOOGLE_API_KEY")
    if not key:
        raise SystemExit("Set GOOGLE_API_KEY in .env")
    evaluate(key)
