import os

from backend.execution.testing import _run_preflight


def test_preflight_catches_missing_fastapi_response_schema(tmp_path):
    app_dir = tmp_path / "app"
    app_dir.mkdir()
    (app_dir / "__init__.py").write_text("", encoding="utf-8")
    (app_dir / "schemas.py").write_text(
        "class BookCreate: pass\n", encoding="utf-8"
    )
    (app_dir / "main.py").write_text(
        "from app import schemas\n"
        "response_model = schemas.BookResponse\n",
        encoding="utf-8",
    )

    env = os.environ.copy()
    env["PYTHONPATH"] = str(tmp_path)

    result = _run_preflight(tmp_path, env, timeout=20)

    assert result["passed"] is False
    assert result["stage"] == "application_import"
    assert "BookResponse" in result["stderr"]
