import hashlib
import os
from sqlalchemy.exc import IntegrityError

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.engine import SessionLocal
from db.models import FileMetadata, AuditTrail, TechnicalLog


def compute_sha256(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def _log(session, level, message, source="ingestor"):
    entry = TechnicalLog(level=level, message=message, source=source)
    session.add(entry)


def ingest_file(filepath, session=None):
    own_session = session is None
    if own_session:
        session = SessionLocal()

    try:
        filename = os.path.basename(filepath)
        file_size = os.path.getsize(filepath)
        file_hash = compute_sha256(filepath)

        record = FileMetadata(
            filename=filename,
            filepath=os.path.abspath(filepath),
            file_size=file_size,
            file_hash=file_hash,
            status="ingested",
        )
        session.add(record)
        session.flush()

        audit = AuditTrail(
            action="FILE_INGESTED",
            entity_type="file_metadata",
            entity_id=record.id,
            details={
                "filename": filename,
                "file_size": file_size,
                "file_hash": file_hash,
            },
            performed_by="system",
        )
        session.add(audit)

        _log(session, "INFO", f"Ingested file: {filename} (hash={file_hash})")
        session.commit()

        return {"success": True, "message": f"Ingested {filename}", "file_id": record.id}

    except IntegrityError:
        session.rollback()
        msg = f"Duplicate file skipped: {os.path.basename(filepath)}"
        _log(session, "WARNING", msg)
        try:
            session.commit()
        except Exception:
            session.rollback()
        return {"success": False, "message": msg, "file_id": None}

    except Exception as exc:
        session.rollback()
        msg = f"Error ingesting {filepath}: {exc}"
        _log(session, "ERROR", msg)
        try:
            session.commit()
        except Exception:
            session.rollback()
        return {"success": False, "message": msg, "file_id": None}

    finally:
        if own_session:
            session.close()
