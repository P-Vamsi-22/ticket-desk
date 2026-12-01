"""Day 14 – structured output: extract name / company / intent from 5 emails into a Pydantic model.

Invalid output triggers one retry, then a clear error (no crash).

    uv run python scripts/day14/04_extract_emails.py
"""
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, Field, ValidationError

from _setup import API_KEY, MODEL


class Contact(BaseModel):
    name: str = Field(description="Sender's full name")
    company: str = Field(description="Sender's company, or 'unknown'")
    intent: Literal["support", "sales", "billing", "complaint", "other"]


EMAILS = [
    "Hi, I'm Priya Nair from Zenith Logistics. Our dashboard has been down since 9am, please help urgently.",
    "Hello team – Arjun Mehta here (BlueRiver Foods). We'd like a quote for 50 more licences next quarter.",
    "Dear support, this is Fatima Khan at Orbit Pharma. Invoice 7781 charges us twice for March.",
    "Your agent was rude on the phone yesterday and nobody called back. – Daniel Roy, Coastal Builders",
    "Hey, Meera here from a small design studio, just wanted to say the new update looks great!",
]

client = genai.Client(api_key=API_KEY, http_options=types.HttpOptions(timeout=20_000))
config = types.GenerateContentConfig(
    system_instruction="Extract the sender's name, company and intent from the email.",
    response_mime_type="application/json",
    response_schema=Contact,  # the SDK turns the Pydantic model into a JSON schema
)


def extract(email: str) -> Contact | None:
    for attempt in (1, 2):
        response = client.models.generate_content(model=MODEL, contents=email, config=config)
        try:
            return Contact.model_validate_json(response.text)  # our own validation is the gate
        except ValidationError as exc:
            print(f"   attempt {attempt}: invalid output ({exc.error_count()} errors) – retrying" if attempt == 1
                  else f"   attempt {attempt}: still invalid – giving up")
    return None


print(f"{'#':<2} {'name':<16} {'company':<20} {'intent':<10}")
for i, email in enumerate(EMAILS, 1):
    contact = extract(email)
    if contact:
        print(f"{i:<2} {contact.name:<16} {contact.company:<20} {contact.intent:<10}")
    else:
        print(f"{i:<2} ERROR: could not get valid output – handle this email manually")
