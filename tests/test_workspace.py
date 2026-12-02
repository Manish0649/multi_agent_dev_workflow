import pytest
from backend.execution.workspace import safe_file_path, write_generated_files, read_project_file

def test_write_and_read_generated_file(monkeypatch, tmp_path):
    monkeypatch.setenv("WORKSPACE_ROOT", str(tmp_path))
    from backend.config import get_settings
    get_settings.cache_clear()
    write_generated_files("demo-id", [{"path": "src/main.py", "content": "print('hi')"}])
    assert read_project_file("demo-id", "src/main.py") == "print('hi')"
    get_settings.cache_clear()

def test_path_traversal_is_rejected(monkeypatch, tmp_path):
    monkeypatch.setenv("WORKSPACE_ROOT", str(tmp_path))
    from backend.config import get_settings
    get_settings.cache_clear()
    with pytest.raises(ValueError):
        safe_file_path("demo-id", "../../outside.txt")
    get_settings.cache_clear()


def test_generated_postgres_default_is_normalized_to_sqlite(monkeypatch, tmp_path):
    monkeypatch.setenv("WORKSPACE_ROOT", str(tmp_path))
    from backend.config import get_settings
    get_settings.cache_clear()

    write_generated_files(
        "sqlite-policy",
        [{
            "path": "backend/app/database.py",
            "content": 'DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg2://user:pass@localhost:5432/app")',
        }],
    )

    generated = read_project_file("sqlite-policy", "backend/app/database.py")
    assert "postgresql" not in generated.lower()
    assert "sqlite:///./app.db" in generated
    get_settings.cache_clear()
