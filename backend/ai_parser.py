"""
Deterministic mock AI parser for the Quick Add feature.

Makes zero network calls and requires zero API keys — every rule below is a
plain string operation. A role-based prompt structure is built for
documentation/demonstration purposes (see build_prompt_messages), mirroring
how a real LLM call would be framed, but it is never sent anywhere; the
actual parsing logic is 100% deterministic.
"""
import re

HIGH_KEYWORDS = ["urgent", "asap"]
LOW_KEYWORDS = ["whenever", "low priority"]
REMOVE_KEYWORDS = ["urgent", "asap", "whenever", "low priority"]

# Checked in this exact order; the text is scanned once per phrase and the
# first phrase (in this list's order — not its position in the text) that
# appears anywhere in the text wins. Two-word "next <weekday>" phrases are
# listed before their bare-weekday counterparts, so a "next friday" match is
# consumed as one whole span before the bare "friday" check ever runs.
DATE_PHRASES = [
    "today",
    "tomorrow",
    "next week",
    "next monday",
    "next tuesday",
    "next wednesday",
    "next thursday",
    "next friday",
    "next saturday",
    "next sunday",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]


def build_prompt_messages(description: str) -> list[dict]:
    """Role-based prompt structure a real LLM call would use. Not invoked."""
    system_prompt = (
        "You convert a free-text task description into structured JSON with "
        "exactly these keys: title (string), priority (one of low, medium, "
        "high), and due_date_hint (a date phrase found in the text, or null "
        "if none is present). Do not explain your reasoning — return only "
        "the JSON object."
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": description},
    ]


def _detect_priority(lower_text: str) -> str:
    if any(kw in lower_text for kw in HIGH_KEYWORDS):
        return "high"
    if any(kw in lower_text for kw in LOW_KEYWORDS):
        return "low"
    return "medium"


def _detect_due_date_hint(lower_text: str):
    for phrase in DATE_PHRASES:
        if phrase in lower_text:
            return phrase
    return None


def _strip_phrase(text: str, phrase: str) -> str:
    pattern = r"\b" + re.escape(phrase) + r"\b"
    return re.sub(pattern, "", text, flags=re.IGNORECASE)


def parse_task_description(description: str) -> dict:
    """Deterministically extract {title, priority, due_date_hint}."""
    original = description or ""
    lower_text = original.lower()

    priority = _detect_priority(lower_text)
    due_date_hint = _detect_due_date_hint(lower_text)

    title = original
    for keyword in REMOVE_KEYWORDS:
        title = _strip_phrase(title, keyword)
    if due_date_hint:
        title = _strip_phrase(title, due_date_hint)

    title = re.sub(r"\s+", " ", title).strip()
    if not title:
        title = "Untitled task"

    # Internal-only prompt representation; never actually dispatched.
    build_prompt_messages(original)

    return {"title": title, "priority": priority, "due_date_hint": due_date_hint}
