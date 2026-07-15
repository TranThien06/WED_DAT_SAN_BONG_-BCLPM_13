import os
import sys
import pytest

# Add backend directory to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Override config's DB_PATH to test database before any other imports
import app.config
TEST_DB_PATH = os.path.join(app.config.BASE_DIR, "data", "football_booking_test.db")
app.config.DB_PATH = TEST_DB_PATH

# Also override scripts.init_db's DB_PATH
import scripts.init_db
scripts.init_db.DB_PATH = TEST_DB_PATH

from main import app
from scripts.init_db import init_db
from fastapi.testclient import TestClient

@pytest.fixture(scope="session", autouse=True)
def init_test_database():
    # Run database initialization
    init_db()
    yield
    # Cleanup test database file after all tests finish
    if os.path.exists(TEST_DB_PATH):
        try:
            os.remove(TEST_DB_PATH)
        except Exception:
            pass

@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
