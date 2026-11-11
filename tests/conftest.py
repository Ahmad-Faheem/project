"""
Test setup.

Tests must run fast and need no real Postgres. So BEFORE importing the app we
point DATABASE_URL at a throwaway SQLite file. The app's engine then uses
SQLite, tables are created, and every test starts from a clean database.
"""
import os
import tempfile

# Must be set before "from app..." so settings/engine pick it up.
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name}"
os.environ["BASE_URL"] = "http://testserver"
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["DEMO_MODE"] = "false"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture()
def client():
    # Fresh schema for each test -> no leakage between tests.
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
