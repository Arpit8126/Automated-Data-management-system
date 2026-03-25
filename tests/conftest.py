import os
import sys
import tempfile
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.engine import engine, SessionLocal
from db.models import Base


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = SessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture()
def temp_watched_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        sample = os.path.join(tmpdir, "sample.txt")
        with open(sample, "w") as f:
            f.write("Hello, this is a test file for ingestion.\n")
        yield tmpdir
