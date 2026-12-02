from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from backend import llm


class ExampleResult(BaseModel):
    value: str


def test_get_chat_model_uses_gemini_configuration(monkeypatch):
    captured = {}

    class FakeGemini:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(
        "backend.llm.get_settings",
        lambda: SimpleNamespace(
            gemini_api_key="test-key",
            gemini_model="gemini-test-model",
            coder_max_output_tokens=8192,
        ),
    )
    monkeypatch.setitem(
        __import__("sys").modules,
        "langchain_google_genai",
        SimpleNamespace(ChatGoogleGenerativeAI=FakeGemini),
    )

    model = llm.get_chat_model()

    assert isinstance(model, FakeGemini)
    assert captured["model"] == "gemini-test-model"
    assert captured["api_key"] == "test-key"
    assert captured["max_output_tokens"] == 8192
    assert "base_url" not in captured


def test_get_chat_model_requires_gemini_key(monkeypatch):
    monkeypatch.setattr(
        "backend.llm.get_settings",
        lambda: SimpleNamespace(
            gemini_api_key=None,
            gemini_model="gemini-test-model",
            coder_max_output_tokens=8192,
        ),
    )
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        llm.get_chat_model()


def test_invoke_structured_uses_native_json_schema(monkeypatch):
    calls = []

    class FakeStructured:
        def invoke(self, messages):
            calls.append(messages)
            return {"value": "complete"}

    class FakeModel:
        def with_structured_output(self, schema, method):
            assert schema is ExampleResult
            assert method == "json_schema"
            return FakeStructured()

    monkeypatch.setattr(
        llm,
        "get_settings",
        lambda: SimpleNamespace(
            coder_max_output_tokens=4096,
            max_output_retry_tokens=8192,
        ),
    )
    monkeypatch.setattr(llm, "get_chat_model", lambda **kwargs: FakeModel())

    result = llm.invoke_structured(
        ExampleResult,
        "system",
        "user",
        max_completion_tokens=4096,
    )

    assert result == ExampleResult(value="complete")
    assert calls


def test_invoke_structured_retries_once_for_truncation(monkeypatch):
    budgets = []
    attempts = {"count": 0}

    class FakeStructured:
        def invoke(self, messages):
            attempts["count"] += 1
            if attempts["count"] == 1:
                raise ValueError("finish_reason MAX_TOKENS: output truncated")
            return ExampleResult(value="complete")

    class FakeModel:
        def with_structured_output(self, schema, method):
            return FakeStructured()

    monkeypatch.setattr(
        llm,
        "get_settings",
        lambda: SimpleNamespace(
            coder_max_output_tokens=4096,
            max_output_retry_tokens=8192,
        ),
    )

    def fake_get_chat_model(**kwargs):
        budgets.append(kwargs["max_completion_tokens"])
        return FakeModel()

    monkeypatch.setattr(llm, "get_chat_model", fake_get_chat_model)
    monkeypatch.setattr(llm.time, "sleep", lambda _: None)

    result = llm.invoke_structured(
        ExampleResult,
        "system",
        "user",
        max_completion_tokens=4096,
    )

    assert result.value == "complete"
    assert budgets == [4096, 8192]


def test_coding_result_defaults_test_command_to_pytest():
    from backend.agents.coder.schemas import CodingResult

    result = CodingResult.model_validate(
        {
            "summary": "CLI implementation",
            "files": [{"path": "main.py", "content": "print('hello')"}],
        }
    )
    assert result.test_command == "pytest"
