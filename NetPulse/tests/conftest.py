import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.main import create_app
from scripts.seed_devices import seed_devices


@pytest.fixture
def client(tmp_path):
    database_engine = create_engine(
        f"sqlite:///{tmp_path / 'api-test.db'}",
        connect_args={"check_same_thread": False},
    )
    application = create_app(database_engine=database_engine)
    with TestClient(application) as test_client:
        seed_devices(database_engine)
        yield test_client
    database_engine.dispose()


@pytest.fixture
def empty_client(tmp_path):
    database_engine = create_engine(
        f"sqlite:///{tmp_path / 'empty-analytics-test.db'}",
        connect_args={"check_same_thread": False},
    )
    application = create_app(database_engine=database_engine)
    with TestClient(application) as test_client:
        yield test_client
    database_engine.dispose()