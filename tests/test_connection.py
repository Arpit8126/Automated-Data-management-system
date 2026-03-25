import os
import sys
from sqlalchemy import text, inspect

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.engine import engine


EXPECTED_TABLES = {"file_metadata", "audit_trail", "technical_logs"}


class TestDatabaseConnection:

    def test_engine_connects(self):
        with engine.connect() as conn:
            assert conn is not None

    def test_expected_tables_exist(self):
        inspector = inspect(engine)
        existing = set(inspector.get_table_names())
        missing = EXPECTED_TABLES - existing
        assert not missing, f"Missing tables: {missing}"

    def test_simple_query(self, db_session):
        result = db_session.execute(text("SELECT 1"))
        assert result.scalar() == 1
