import os
import sys
import pytest
from sqlalchemy import create_engine, text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import DB_HOST, DB_PORT, DB_NAME


READONLY_URL = (
    f"postgresql+psycopg2://readonly_user:readonly_pass@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)


def _readonly_engine():
    return create_engine(READONLY_URL, echo=False)


class TestPermissions:

    def test_readonly_denied_insert(self):
        eng = _readonly_engine()
        with eng.connect() as conn:
            with pytest.raises(Exception) as exc_info:
                conn.execute(
                    text(
                        "INSERT INTO file_metadata "
                        "(filename, filepath, file_size, file_hash, status, ingested_at) "
                        "VALUES ('x', '/x', 0, 'abc', 'test', NOW())"
                    )
                )
                conn.commit()
            assert "permission denied" in str(exc_info.value).lower()
        eng.dispose()

    def test_readonly_allowed_select(self):
        eng = _readonly_engine()
        with eng.connect() as conn:
            result = conn.execute(text("SELECT count(*) FROM file_metadata"))
            count = result.scalar()
            assert count is not None
        eng.dispose()
