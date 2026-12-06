import os
import shutil
import tempfile
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

test_root = tempfile.mkdtemp(prefix="resume-copilot-tests-")
test_db_path = os.path.join(test_root, "test.db")
test_upload_dir = os.path.join(test_root, "uploads")

os.environ["DATABASE_URL"] = f"sqlite:///{test_db_path}"
os.environ["UPLOAD_DIR"] = test_upload_dir
os.environ["MAX_UPLOAD_SIZE_MB"] = "10"
os.environ["MAX_STORAGE_SIZE_MB"] = "100"

from app.database.base import Base
from app.database.session import engine
from app.main import app


@pytest.fixture
def client() -> Iterator[TestClient]:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    os.makedirs(test_upload_dir, exist_ok=True)

    with TestClient(app) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=engine)
    shutil.rmtree(test_upload_dir, ignore_errors=True)
    os.makedirs(test_upload_dir, exist_ok=True)


@pytest.fixture(scope="session", autouse=True)
def cleanup_test_files() -> Iterator[None]:
    yield
    shutil.rmtree(test_root, ignore_errors=True)
