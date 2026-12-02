import json

from backend.llm import invoke_structured
from backend.agents.coder.schemas import CodingResult
from backend.agents.coder.prompts import CODER_SYSTEM_PROMPT


def _bounded_text(value, limit: int) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    if len(text) <= limit:
        return text
    return text[:limit] + "\\n[Context shortened to fit the model request budget.]"


def implement_project(
    user_story: str,
    plan: dict,
    feedback: str | None = None,
    existing_files: dict[str, str] | None = None,
) -> CodingResult:
    from backend.config import get_settings

    settings = get_settings()
    prompt_limit = settings.max_prompt_chars
    repair_limit = settings.max_repair_context_chars

    repair_context = ""
    if existing_files:
        repair_context = "\\nExisting project source (use as the source of truth):\\n"
        used = 0
        for path, content in existing_files.items():
            entry = f"\\n--- {path} ---\\n{content}\\n"
            if used + len(entry) > repair_limit:
                break
            repair_context += entry
            used += len(entry)
        repair_context += (
            "\\nReturn complete contents only for files that must change. "
            "Do not repeat unchanged files."
        )

    prompt = f"""USER STORY:
{_bounded_text(user_story, 6000)}

APPROVED PLAN:
{_bounded_text(plan, 10000)}

FEEDBACK / ERRORS:
{_bounded_text(feedback or "No previous feedback.", 3000)}

{repair_context}

Implement only the approved scope. Return the smallest complete set of files needed.
Keep code and summary concise. Include tests; the test command defaults to pytest.
For repairs, preserve working behavior and change only files required to fix the issue.
"""
    prompt = _bounded_text(prompt, prompt_limit)
    output_budget = (
        settings.repair_max_output_tokens if existing_files
        else settings.coder_max_output_tokens
    )
    return invoke_structured(
        CodingResult,
        CODER_SYSTEM_PROMPT,
        prompt,
        max_completion_tokens=output_budget,
    )
