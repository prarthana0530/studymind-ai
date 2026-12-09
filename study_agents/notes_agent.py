from study_agents.llm import complete

# Gemini has a large context window, so one request is enough for most PDFs.
MAX_CHARS = 200000

STYLES = {
    "Short summary": "Write a clear summary in 5 to 8 bullet points.",
    "Detailed study notes": (
        "Write organized study notes with headings, bullet points, and short explanations. "
        "Bold the important terms."
    ),
    "Key terms and definitions": "List the important terms with a one-sentence definition each.",
    "Revision cheat sheet": (
        "Write a compact one-page revision sheet: main ideas, formulas or facts to remember, "
        "and common mistakes. Use Markdown."
    ),
}

SYSTEM = (
    "You are a study assistant that turns study material into notes for students. "
    "Use only the material provided. Do not invent facts. Format the answer in Markdown."
)


def generate_notes(text: str, style: str) -> tuple[str, bool]:
    """Return (notes, was_truncated). Raises AIUnavailable if the AI call fails."""
    truncated = len(text) > MAX_CHARS
    text = text[:MAX_CHARS]
    notes = complete(SYSTEM, f"{STYLES[style]}\n\nMaterial:\n{text}")
    return notes, truncated