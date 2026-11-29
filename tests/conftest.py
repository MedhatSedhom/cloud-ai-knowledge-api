import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def client(tmp_path):
    app = create_app(db_path=str(tmp_path / "test.db"), seed=True)
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def empty_client(tmp_path):
    app = create_app(db_path=str(tmp_path / "empty.db"), seed=False)
    with TestClient(app) as c:
        yield c
