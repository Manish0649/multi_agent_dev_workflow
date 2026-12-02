from pathlib import Path
import re
from backend.config import get_settings

def project_root(project_id: str) -> Path:
    if not project_id or any(ch in project_id for ch in ("/", "\\", "..")):
        raise ValueError("Invalid project identifier.")
    base = get_settings().workspace_path.resolve()
    root = (base / project_id).resolve()
    if base not in root.parents:
        raise ValueError("Project path escapes workspace.")
    root.mkdir(parents=True, exist_ok=True)
    return root

def safe_file_path(project_id: str, relative_path: str) -> Path:
    if not relative_path or Path(relative_path).is_absolute():
        raise ValueError("File path must be relative.")
    root = project_root(project_id)
    target = (root / relative_path).resolve()
    if target != root and root not in target.parents:
        raise ValueError("File path escapes project workspace.")
    return target

def _enforce_sqlite_default(relative_path: str, content: str) -> str:
    """Replace hardcoded PostgreSQL URL defaults in generated config/source files.

    The generated-project policy is SQLite-first. Runtime DATABASE_URL can still
    be explicitly supplied by the user, but generated defaults must not require
    a local PostgreSQL service or credentials.
    """
    suffix = Path(relative_path).suffix.lower()
    name = Path(relative_path).name.lower()
    eligible = suffix in {".py", ".toml", ".ini", ".yaml", ".yml", ".env"} or name.startswith(".env.")
    if not eligible:
        return content

    # Handles URLs in Python defaults, settings, and environment examples.
    postgres_url = re.compile(
        r"(?i)(?:postgresql(?:\+\w+)?|postgres)://[^\s\"'`]+"
    )
    return postgres_url.sub("sqlite:///./app.db", content)


def write_generated_files(project_id: str, files: list[dict]) -> list[str]:
    written = []
    for item in files:
        target = safe_file_path(project_id, item["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        content = _enforce_sqlite_default(item["path"], item["content"])
        target.write_text(content, encoding="utf-8")
        written.append(str(target.relative_to(project_root(project_id))).replace("\\", "/"))
    return written

def list_project_files(project_id: str) -> list[str]:
    root = project_root(project_id)
    return sorted(str(p.relative_to(root)).replace("\\", "/") for p in root.rglob("*") if p.is_file())

def read_project_file(project_id: str, relative_path: str) -> str:
    target = safe_file_path(project_id, relative_path)
    if not target.is_file():
        raise FileNotFoundError(relative_path)
    return target.read_text(encoding="utf-8")
