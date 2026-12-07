import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

test_db = Path(tempfile.mkdtemp(prefix="hunter-tests-")) / "test.db"
os.environ["DATABASE_URL"] = "sqlite:///" + test_db.as_posix()

from backend.db import Base, engine  # noqa: E402
from backend.main import app, rate_buckets  # noqa: E402


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    rate_buckets.clear()
    with TestClient(app, headers={"X-Requested-With": "LeadHunter"}) as c:
        yield c


@pytest.fixture
def account(client):
    result = client.post("/api/auth/register", json={"email": "owner@example.test", "password": "test-password-1234", "organization": "Test Ajansı"})
    assert result.status_code == 200, result.text
    return client
