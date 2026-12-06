"""FixIt core: answers washing machine problems ONLY from the manual,
and verifies that the quoted source line really exists in the manual."""
import json
import os
import re
import time
from pathlib import Path

try:  # load GEMINI_API_KEY from a .env file if python-dotenv is installed
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

MODEL = os.getenv("FIXIT_MODEL", "gemini-3.8-flash")  
MANUAL_PATH = os.getenv("FIXIT_MANUAL", "manual.txt")

SYSTEM = (
    "You are a washing machine support assistant. Answer ONLY using the MANUAL "
    "provided. Never use outside knowledge. If the manual does not clearly cover "
    "the problem, set found to false. If an image of the machine display is "
    "attached, read the error code from it first. Return ONLY JSON."
)

SCHEMA = (
    '{"found": true|false, '
    '"quote": "ONE sentence copied word-for-word from the manual (empty if not found)", '
    '"cause": "short plain explanation", '
    '"steps": ["short steps"], '
    '"call_technician": true|false, '
    '"safety": "safety warning from the manual, or empty"}'
)


def load_manual(path=None):
    return Path(path or MANUAL_PATH).read_text(encoding="utf-8")


def norm(text):
    return re.sub(r"\s+", " ", str(text)).strip().lower()


def quote_is_verified(quote, manual):
    """True only if the quoted line really appears in the manual."""
    return bool(quote) and norm(quote) in norm(manual)


def parse_json(text):
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON found in model reply")
    return json.loads(text[start : end + 1])


def build_prompt(problem, manual, language):
    lang = "simple Hindi (Devanagari script)" if language == "Hindi" else "simple English"
    return (
        f"MANUAL:\n{manual}\n\nPROBLEM: {problem}\n\n"
        f"Write cause and steps in {lang}. Keep the quote in the manual's own words.\n"
        f"Return ONLY JSON in this shape: {SCHEMA}"
    )


def apply_safety_checks(result, manual):
    """Never trust the model blindly: unverified answers become refusals."""
    result["verified"] = quote_is_verified(result.get("quote", ""), manual)
    if result.get("found") and not result["verified"]:
        result.update(
            found=False,
            quote="",
            cause="",
            steps=[],
            call_technician=True,
            safety="",
            note="The answer could not be verified against the manual, so it was blocked.",
        )
    return result


def answer(problem, manual, language="English", image_bytes=None,
           image_type="image/jpeg", client=None):
    from google import genai  
    from google.genai import types

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY")) 
    parts = []
    if image_bytes:
        parts.append(types.Part.from_bytes(data=image_bytes, mime_type=image_type))
    parts.append(build_prompt(problem, manual, language))
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM,
        response_mime_type="application/json",
        temperature=0,
    )
    last_error = None
    for attempt in range(3):  # the free tier has rate limits, so retry politely
        try:
            reply = client.models.generate_content(model=MODEL, contents=parts, config=config)
            return apply_safety_checks(parse_json(reply.text), manual)
        except Exception as e:
            last_error = e
            time.sleep(5 * (attempt + 1))
    raise last_error
