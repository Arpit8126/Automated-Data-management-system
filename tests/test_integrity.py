import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from automation.ingestor import ingest_file, compute_sha256
from db.models import FileMetadata, AuditTrail, TechnicalLog


SAMPLE_CONTENT = b"sample payload for integrity testing"


def _create_temp_file(directory, name="test_payload.txt"):
    path = os.path.join(directory, name)
    with open(path, "wb") as f:
        f.write(SAMPLE_CONTENT)
    return path


class TestDataIntegrity:

    def test_ingest_file_creates_record(self, db_session, temp_watched_dir):
        path = _create_temp_file(temp_watched_dir)
        result = ingest_file(path, session=db_session)

        assert result["success"] is True

        record = db_session.query(FileMetadata).filter_by(id=result["file_id"]).first()
        assert record is not None
        assert record.filename == "test_payload.txt"
        assert record.file_size == len(SAMPLE_CONTENT)
        assert record.file_hash == compute_sha256(path)

    def test_duplicate_file_rejected(self, db_session, temp_watched_dir):
        path = _create_temp_file(temp_watched_dir)
        first = ingest_file(path, session=db_session)
        assert first["success"] is True

        second = ingest_file(path, session=db_session)
        assert second["success"] is False
        assert "duplicate" in second["message"].lower()

    def test_audit_trail_created(self, db_session, temp_watched_dir):
        path = _create_temp_file(temp_watched_dir, name="audit_test.txt")
        result = ingest_file(path, session=db_session)
        assert result["success"] is True

        audit = (
            db_session.query(AuditTrail)
            .filter_by(entity_type="file_metadata", entity_id=result["file_id"])
            .first()
        )
        assert audit is not None
        assert audit.action == "FILE_INGESTED"

    def test_technical_log_created(self, db_session, temp_watched_dir):
        path = _create_temp_file(temp_watched_dir, name="log_test.txt")
        result = ingest_file(path, session=db_session)
        assert result["success"] is True

        log = (
            db_session.query(TechnicalLog)
            .filter_by(level="INFO")
            .order_by(TechnicalLog.id.desc())
            .first()
        )
        assert log is not None
        assert "log_test.txt" in log.message
