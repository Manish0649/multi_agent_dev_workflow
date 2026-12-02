"""Gemini-only LLM client and structured-output invocation helpers."""

from __future__ import annotations

import time
from typing import Any, TypeVar

from pydantic import BaseModel

from backend.config import get_settings

T = TypeVar("T", bound=BaseModel)


def get_chat_model(
    temperature: float = 0.1,
    max_completion_tokens: int | None = None,
):
    """Create a Gemini chat model.

    The temperature argument remains for backwards compatibility with existing
    agent calls. It is intentionally not sent because newer Gemini model
    families may not support custom sampling parameters.
    """
    del temperature

    settings = get_settings()
    if not settings.gemini_api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Add your Google AI Studio API key to .env."
        )

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
    except ImportError as exc:
        raise RuntimeError(
            "Gemini dependency is missing. Run: pip install -r requirements.txt"
        ) from exc

    output_budget = max_completion_tokens or settings.coder_max_output_tokens
    return ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        api_key=settings.gemini_api_key,
        max_output_tokens=output_budget,
        max_retries=2,
        timeout=120,
    )


def _is_truncation_error(exc: Exception) -> bool:
    message = str(exc).lower()
    indicators = (
        "max_tokens",
        "max tokens",
        "max_output_tokens",
        "max completion tokens",
        "finish_reason",
        "finish reason",
        "response was truncated",
        "incomplete json",
        "jsondecodeerror",
        "unexpected end",
        "expecting value",
        "expecting ',' delimiter",
        "unterminated",
        "field required",
    )
    return any(indicator in message for indicator in indicators)


def invoke_structured(
    schema: type[T],
    system_prompt: str,
    user_prompt: str,
    max_completion_tokens: int | None = None,
) -> T:
    """Call Gemini with native JSON-schema output and validate the result.

    A single bounded retry with a larger output budget is made only when the
    provider/parser reports a truncation-like failure. Quota/auth/schema errors
    are surfaced immediately instead of repeatedly consuming API quota.
    """
    settings = get_settings()
    initial_budget = max_completion_tokens or settings.coder_max_output_tokens
    retry_budget = max(initial_budget, settings.max_output_retry_tokens)
    budgets = [initial_budget]
    if retry_budget > initial_budget:
        budgets.append(retry_budget)

    last_error: Exception | None = None
    for attempt, budget in enumerate(budgets):
        model = get_chat_model(max_completion_tokens=budget)
        structured = model.with_structured_output(schema, method="json_schema")
        try:
            result: Any = structured.invoke(
                [
                    ("system", system_prompt),
                    ("human", user_prompt),
                ]
            )
            if isinstance(result, schema):
                return result
            if isinstance(result, dict):
                return schema.model_validate(result)
            raise TypeError(
                f"Gemini returned {type(result).__name__}; expected "
                f"{schema.__name__} or a dictionary."
            )
        except Exception as exc:
            last_error = exc
            if attempt + 1 >= len(budgets) or not _is_truncation_error(exc):
                message = str(exc)
                if "api key" in message.lower() or "api_key" in message.lower():
                    raise RuntimeError(
                        "Gemini authentication failed. Check GEMINI_API_KEY in .env."
                    ) from exc
                raise
            # Avoid a rapid repeat if the provider reports a transient response.
            time.sleep(0.5)

    if last_error:
        raise last_error
    raise RuntimeError("Gemini structured generation failed without an error detail.")
