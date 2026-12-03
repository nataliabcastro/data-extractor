"""Calls the LLM with structured output and validates the result with Pydantic."""
import os
import time
from datetime import date
from typing import Optional

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from schemas import Extraction

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY not found. Create a .env file in the project root (see .env.example).")

MODEL = os.getenv("GEMINI_MODEL")
if not MODEL:
    raise RuntimeError("GEMINI_MODEL not found. Add a model name from your available models list to .env.")

client = genai.Client(api_key=API_KEY)

BASE_PROMPT = """You are an assistant that extracts structured information from emails and meeting notes.

Reference date (today): {today} ({weekday})

Rules:
1. Extract ONLY what is in the text. Never invent names, dates or tasks.
2. Convert relative dates ("tomorrow", "next Friday", "on the 20th") to YYYY-MM-DD using the reference date.
3. A task is an action that someone committed to or was assigned to do. Suggestions without a decision are NOT tasks.
4. If the owner or the due date is unclear, use null.
5. Do not list the same person twice.
6. Keep names, descriptions and the summary in the same language as the original text.
7. A decision is something the group agreed on or approved. Suggestions or open discussions are NOT decisions.

TEXT:
\"\"\"
{text}
\"\"\"
"""

RETRYABLE_STATUS_CODES = (429, 503)  # rate limited / model overloaded


def extract(text: str, today: Optional[date] = None, max_attempts: int = 3) -> Extraction:
    """Extract people, dates, tasks and decisions from a text, retrying on API and validation errors."""
    today = today or date.today()
    prompt = BASE_PROMPT.format(today=today.isoformat(), weekday=today.strftime("%A"), text=text)

    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_json_schema=Extraction.model_json_schema(),
        temperature=0,  # more predictable answers
    )

    last_error = None
    for attempt in range(1, max_attempts + 1):
        current_prompt = prompt
        if last_error:
            current_prompt += (
                "\n\nATTENTION: your previous answer failed validation with this error:\n"
                f"{last_error}\nFix it and answer again."
            )

        try:
            response = client.models.generate_content(
                model=MODEL, contents=current_prompt, config=config
            )
        except errors.APIError as error:
            if error.code in RETRYABLE_STATUS_CODES and attempt < max_attempts:
                wait = 10 * attempt  # 10s, then 20s
                print(f"[attempt {attempt}] API busy ({error.code}), waiting {wait}s...")
                time.sleep(wait)
                continue
            raise

        try:
            return Extraction.model_validate_json(response.text)
        except ValidationError as error:
            last_error = str(error)
            if attempt < max_attempts:
                print(f"[attempt {attempt}] validation failed, retrying...")

    raise RuntimeError(f"Extraction failed after {max_attempts} attempts: {last_error}")