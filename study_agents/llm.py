import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.6-flash")


class AIUnavailable(Exception):
    """Raised when the AI cannot give an answer. The message is safe to show to the user."""


def complete(system_prompt: str, user_prompt: str) -> str:
    """One-shot Gemini call with retry and model fallback. Returns the text or raises AIUnavailable."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        raise AIUnavailable(
            "GEMINI_API_KEY is not configured. Add it to the .env file in the project root, then restart the app."
        )

    client = genai.Client(api_key=api_key)
    models = [MODEL]
    if FALLBACK_MODEL and FALLBACK_MODEL != MODEL:
        models.append(FALLBACK_MODEL)

    quota_limited = False
    for model in models:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(system_instruction=system_prompt),
                )
                if response.text:
                    return response.text
                raise AIUnavailable(
                    "Gemini returned an empty response. The text may have been blocked. Try again or use different text."
                )
            except APIError as e:
                if e.code == 429:
                    quota_limited = True
                    break  # try the fallback model
                if e.code != 503:
                    raise AIUnavailable(f"The Gemini request failed: {e}") from e
                if attempt == 0:
                    time.sleep(1)

    if quota_limited:
        raise AIUnavailable(
            "Gemini's quota is currently used up for the configured models. "
            "Try again later, or change GEMINI_MODEL / GEMINI_FALLBACK_MODEL in your .env file."
        )
    raise AIUnavailable("Gemini is busy right now. Please wait a minute and try again.")