import csv
import json
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
PROMPT = """Generate 40 realistic, varied customer support tickets for an e-commerce and fintech company (orders, payments,
subscriptions, refunds, shipping, account access, app bugs, fraud, product questions, praise). Mix tones (angry, frustrated,
neutral, happy) and urgency, and vary length from one line to four lines. Include some order numbers.
Return ONLY a JSON array of objects with the keys "subject" and "body"."""

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
resp = client.models.generate_content(
    model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
    contents=PROMPT,
    config=types.GenerateContentConfig(response_mime_type="application/json", temperature=1.0),
)
tickets = json.loads(resp.text)
with open("data/sample_tickets.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "subject", "body"])
    for i, t in enumerate(tickets, 1):
        w.writerow([i, t["subject"], t["body"]])
print(len(tickets), "sample tickets written")
