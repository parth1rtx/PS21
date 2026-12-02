import os
import tempfile
from pathlib import Path

# Must be set BEFORE the app is imported. Tests never touch a real database.
_tmp = tempfile.mkdtemp()
os.environ["PHISHGUARD_DATABASE_URL"] = f"sqlite:///{Path(_tmp, 'test.db').as_posix()}"
os.environ["PHISHGUARD_RATE_LIMIT_ANALYZE"] = "0"
os.environ["PHISHGUARD_RATE_LIMIT_OTHER"] = "0"
os.environ.pop("PHISHGUARD_API_KEY", None)

import pytest
from app.database.models import Base
from app.database.session import engine


@pytest.fixture(scope="session", autouse=True)
def _create_tables():
    Base.metadata.create_all(engine)
    yield
    engine.dispose()