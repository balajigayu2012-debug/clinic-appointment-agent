"""Checks that the API key is found and Gemini answers. Never prints the key."""
import os, urllib.error
from dotenv import load_dotenv
import agent

load_dotenv()
key = os.getenv("GOOGLE_API_KEY")
print("Key found:", bool(key))
if key:
    try:
        print("Gemini says:", agent.text_of(agent.call_gemini(key, [{"role": "user", "parts": [{"text": "hi"}]}])))
    except urllib.error.HTTPError as e:
        print(e.code, e.read().decode()[:600])
    except Exception as e:
        print("Error:", e)
