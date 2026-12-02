def normalize_feedback(feedback: str | None) -> str:
    cleaned = (feedback or "").strip()
    if not cleaned:
        return "Inspect the implementation against the approved plan and fix unmet acceptance criteria."
    return cleaned
