from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, BigInteger, Text, DateTime, JSON, Index
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class FileMetadata(Base):
    __tablename__ = "file_metadata"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(512), nullable=False)
    filepath = Column(Text, nullable=False)
    file_size = Column(BigInteger, nullable=False)
    file_hash = Column(String(64), nullable=False, unique=True)
    status = Column(String(50), nullable=False, default="ingested")
    ingested_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        Index("ix_file_metadata_hash", "file_hash"),
    )

    def __repr__(self):
        return f"<FileMetadata(id={self.id}, filename='{self.filename}')>"


class AuditTrail(Base):
    __tablename__ = "audit_trail"

    id = Column(Integer, primary_key=True, autoincrement=True)
    action = Column(String(100), nullable=False)
    entity_type = Column(String(100), nullable=False)
    entity_id = Column(Integer, nullable=True)
    details = Column(JSON, nullable=True)
    performed_by = Column(String(100), nullable=False, default="system")
    performed_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self):
        return f"<AuditTrail(id={self.id}, action='{self.action}')>"


class TechnicalLog(Base):
    __tablename__ = "technical_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    level = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)
    source = Column(String(200), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self):
        return f"<TechnicalLog(id={self.id}, level='{self.level}')>"
