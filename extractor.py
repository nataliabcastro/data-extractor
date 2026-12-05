"""Calls Claude with structured output and validates the result with Pydantic."""
import os
from datetime import date
from typing import Optional

from anthropic import Anthropic
from dotenv import load_dotenv
from pydantic import ValidationError

from schemas import Extraction

load_dotenv()

API_KEY = os.getenv("ANTHROPIC_API_KEY")
if not API_KEY:
    raise RuntimeError("ANTHROPIC_API_KEY not found. Create a .env file in the project root (see .env.example).")

MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")

# The SDK already retries rate limits (429) and overloaded errors (529) on its own.
client = Anthropic(api_key=API_KEY, max_retries=3)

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


def extract(text: str, today: Optional[date] = None, max_attempts: int = 3) -> Extraction:
    """Extract people, dates, tasks and decisions from a text, retrying on validation errors."""
    today = today or date.today()
    prompt = BASE_PROMPT.format(today=today.isoformat(), weekday=today.strftime("%A"), text=text)

    last_error = None
    for attempt in range(1, max_attempts + 1):
        current_prompt = prompt
        if last_error:
            current_prompt += (
                "\n\nATTENTION: your previous answer failed validation with this error:\n"
                f"{last_error}\nFix it and answer again."
            )

        try:
            response = client.messages.parse(
                model=MODEL,
                max_tokens=4096,
                output_format=Extraction,
                messages=[{"role": "user", "content": current_prompt}],
            )
            return response.parsed_output
        except ValidationError as error:
            last_error = str(error)
            if attempt < max_attempts:
                print(f"[attempt {attempt}] validation failed, retrying...")

    raise RuntimeError(f"Extraction failed after {max_attempts} attempts: {last_error}")