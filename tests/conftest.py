import pytest
from fastapi.testclient import TestClient
from backend.config import get_settings
from backend.database import db as database
from backend.main import app

@pytest.fixture()
def client(monkeypatch, tmp_path):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")
    monkeypatch.setenv("WORKSPACE_ROOT", str(tmp_path / "workspace"))
    get_settings.cache_clear()
    database.engine.dispose()
    database.engine = database._engine()
    database.SessionLocal.configure(bind=database.engine)
    database.init_db()
    with TestClient(app) as test_client:
        yield test_client
    database.Base.metadata.drop_all(bind=database.engine)
    database.engine.dispose()
    get_settings.cache_clear()
