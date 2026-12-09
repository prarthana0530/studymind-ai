import json
import re
from datetime import date, timedelta

from study_agents.llm import AIUnavailable, complete

MAX_DAYS = 28  # plan at most 4 weeks ahead so the answer stays short and reliable

SYSTEM = (
    "You are a study planner for students. Reply with a JSON array only. "
    "No explanations and no Markdown code fences."
)


def _extract_json(raw: str):
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
    match = re.search(r"\[.*\]", raw, re.DOTALL)
    return json.loads(match.group(0) if match else raw)


def generate_plan(subjects: list[str], exam_date: date, hours_per_day: float, focus: str = "",
                  today: date | None = None) -> tuple[list[dict], date]:
    """Return (tasks, last_planned_day). Each task: {due_date, subject, title, minutes}.
    Raises ValueError for bad input and AIUnavailable if the AI fails."""
    today = today or date.today()
    if exam_date <= today:
        raise ValueError("Pick an exam date after today.")
    last_day = min(exam_date - timedelta(days=1), today + timedelta(days=MAX_DAYS - 1))
    daily_cap = int(hours_per_day * 60)

    prompt = (
        f"Today is {today.isoformat()}. Create a day-by-day study plan from {today.isoformat()} "
        f"to {last_day.isoformat()} (inclusive) for an exam on {exam_date.isoformat()}.\n"
        f"Subjects: {', '.join(subjects)}\n"
        f"Study time available: {hours_per_day} hours per day. Never plan more than {daily_cap} minutes on one day.\n"
        f"Notes from the student: {focus.strip() or 'none'}\n\n"
        "Rules:\n"
        "- Each task is 20 to 90 minutes and says exactly what to do (for example 'Solve 10 problems on integration').\n"
        "- Give weaker or harder subjects more time and mix subjects across each week.\n"
        "- Include revision and practice tests in the last 2 or 3 days.\n"
        "- Make one day each week lighter.\n\n"
        'Return a JSON array. Each item: {"date": "YYYY-MM-DD", "subject": "...", "task": "...", "minutes": 45}'
    )
    raw = complete(SYSTEM, prompt)

    try:
        items = _extract_json(raw)
    except (json.JSONDecodeError, ValueError):
        raise AIUnavailable("The AI did not return a usable plan. Please try again.") from None

    used: dict[date, int] = {}
    plan = []
    for item in items if isinstance(items, list) else []:
        try:
            day = date.fromisoformat(str(item["date"])[:10])
            minutes = max(10, min(240, int(item["minutes"])))
            title, subject = str(item["task"]).strip(), str(item.get("subject", "")).strip()
        except (KeyError, ValueError, TypeError):
            continue
        if not title or not (today <= day <= last_day) or used.get(day, 0) + minutes > daily_cap:
            continue
        used[day] = used.get(day, 0) + minutes
        plan.append({"due_date": day, "subject": subject, "title": title, "minutes": minutes})

    if not plan:
        raise AIUnavailable("The AI did not return a usable plan. Please try again.")
    return sorted(plan, key=lambda t: t["due_date"]), last_day