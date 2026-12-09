import os
from pathlib import Path
import time
from collections.abc import Iterator

from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.6-flash")

SYSTEM_PROMPT = (
    "You are StudyMind, a patient and friendly tutor for students. "
    "Explain concepts step by step in simple language, use short examples, "
    "and end with a quick question that checks understanding when it helps. "
    "If you are not sure about something, say so instead of guessing."
)


def stream_ai(history: list[dict]) -> Iterator[str]:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        yield (
            "GEMINI_API_KEY is not configured. Get a key from "
            "https://aistudio.google.com/apikey, add it to the project-root "
            ".env file (see .env.example), then restart the app."
        )
        return

    client = genai.Client(api_key=api_key)
    contents = [
        types.Content(
            role="user" if message["role"] == "user" else "model",
            parts=[types.Part.from_text(text=message["content"])],
        )
        for message in history[-20:]
    ]

    models = [MODEL]
    if FALLBACK_MODEL and FALLBACK_MODEL != MODEL:
        models.append(FALLBACK_MODEL)

    quota_limited = False
    for model in models:
        for attempt in range(2):
            received_text = False
            try:
                response_stream = client.models.generate_content_stream(
                    model=model,
                    contents=contents,
                    config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
                )
                for response in response_stream:
                    if response.text:
                        received_text = True
                        yield response.text
                if not received_text:
                    yield "Gemini returned an empty response. Please try again."
                return
            except APIError as e:
                if received_text:
                    yield "\n\n(Response interrupted. Please try again.)"
                    return
                if e.code == 429:
                    quota_limited = True
                    break
                if e.code != 503:
                    yield f"The Gemini request failed: {e}"
                    return
                if attempt == 0:
                    time.sleep(1)

    if quota_limited:
        yield (
            "Gemini's free-tier quota is currently unavailable for the configured "
            "models. Try again after the quota resets, or change GEMINI_MODEL and "
            "GEMINI_FALLBACK_MODEL in your .env file."
        )
    else:
        yield (
            "Gemini is temporarily experiencing high demand on both models. "
            "Please wait a minute and try again."
        )
