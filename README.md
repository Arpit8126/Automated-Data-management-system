# Automated Data Management System

An event-driven file ingestion pipeline built with Python and PostgreSQL, designed to enforce data integrity, maintain an immutable audit trail, and restrict database access through role-based permissions.

---

## Problem Statement

In environments where files are manually ingested into databases, several risks emerge:

- **Data Duplication:** Without a deduplication mechanism, identical files can be ingested multiple times, corrupting datasets and inflating storage costs.
- **No Audit Trail:** Manual workflows rarely produce a reliable record of what was ingested, when, and by whom — making incident investigation and compliance audits difficult.
- **Uncontrolled Access:** When every operator has full read-write access to production tables, accidental or unauthorized modifications become inevitable.

This system addresses all three by replacing manual ingestion with automatic, policy-enforced processing.

---

## The Solution — Event-Driven Ingestion

The system uses an **Observer Pattern** implementation (via Python's `watchdog` library) to monitor a target directory for filesystem events. When a new file is created in the watched directory, the observer triggers the ingestion pipeline without polling or manual intervention.

**How it works:**

1. A `FileSystemEventHandler` subclass listens for `on_created` events.
2. On detection, the handler passes the file path to the ingestion engine.
3. The ingestion engine computes a cryptographic hash, validates uniqueness, persists metadata, and writes audit and log entries — all within a single database transaction.

This decouples file arrival from processing logic, making the system extensible (additional handlers can be registered for different event types or file formats without modifying the core pipeline).

---

## Technical Architecture

### SHA-256 Cryptographic Deduplication

Every file processed by the ingestion engine is hashed using **SHA-256** before any database write occurs. The resulting 64-character hex digest is stored in the `file_metadata` table with a **unique constraint** at the database level.

- If a file with an identical hash already exists, PostgreSQL rejects the insert via an `IntegrityError`, and the system logs the duplicate attempt.
- This guarantees that deduplication is enforced by the database engine itself, not just application logic — preventing race conditions in concurrent ingestion scenarios.

### Role-Based Access Control (RBAC)

Access control is enforced **at the PostgreSQL level**, not in application code. The schema setup provisions two distinct roles:

| Role | Privileges | Purpose |
|---|---|---|
| `postgres` (admin) | Full DDL + DML | Schema management, ingestion writes |
| `readonly_user` | `SELECT` only | Reporting, monitoring, external consumers |

The `readonly_user` role is granted `CONNECT`, `USAGE ON SCHEMA`, and `SELECT ON ALL TABLES` — with `ALTER DEFAULT PRIVILEGES` ensuring future tables inherit the same restrictions. This enforces the **principle of least privilege**: consumers who only need to read data cannot accidentally (or maliciously) modify it.

### Immutable Audit Trail

Every ingestion event produces a corresponding row in the `audit_trail` table:

| Column | Description |
|---|---|
| `action` | Operation type (e.g., `FILE_INGESTED`) |
| `entity_type` | Table affected (e.g., `file_metadata`) |
| `entity_id` | Primary key of the affected row |
| `details` | JSON payload with filename, file size, and hash |
| `performed_by` | Identity of the actor (defaults to `system`) |
| `performed_at` | UTC timestamp |

Audit rows are append-only — the application never issues `UPDATE` or `DELETE` against this table. Combined with the RBAC restrictions, this creates a compliance-ready log suitable for traceability requirements.

### Database Schema Overview

```
file_metadata          audit_trail            technical_logs
├── id (PK)            ├── id (PK)            ├── id (PK)
├── filename           ├── action             ├── level
├── filepath           ├── entity_type        ├── message
├── file_size          ├── entity_id          ├── source
├── file_hash (UQ)     ├── details (JSON)     └── created_at
├── status             ├── performed_by
└── ingested_at        └── performed_at
```

---

## Testing & Reliability

The test suite contains **9 automated tests** across three modules, all executed with `pytest`.

### Transactional Isolation Strategy

Each test runs inside its own **database transaction that is rolled back after execution**. This is implemented in the `conftest.py` fixture layer:

1. A raw database connection is opened.
2. A transaction is started via `connection.begin()`.
3. A scoped `Session` is bound to that connection and yielded to the test.
4. After the test completes (pass or fail), the session is closed and the transaction is rolled back.

This guarantees:

- **Test independence:** No test can observe data written by another test.
- **Database consistency:** The test database is never polluted with residual test data.
- **Speed:** Rollback is faster than `DROP`/`CREATE` cycles, keeping the suite under 0.5 seconds.

### Test Coverage

| Module | Tests | What is verified |
|---|---|---|
| `test_connection` | 3 | Engine connectivity, table existence, basic query execution |
| `test_integrity` | 4 | Correct ingestion, SHA-256 hash validation, duplicate rejection, audit trail generation |
| `test_permissions` | 2 | `INSERT` denied for read-only role, `SELECT` permitted for read-only role |

---

## Source Control — GitFlow Branching Strategy

The repository follows a **GitFlow** branching model:

| Branch | Role |
|---|---|
| `main` | Stable, release-ready code. Only receives merges from `develop` after verification. |
| `develop` | Integration branch. All feature work merges here first. |
| `feature/*` | Short-lived branches for individual features, created from and merged back into `develop`. |

This structure ensures that `main` always reflects a tested, deployable state, while `develop` serves as the staging area for integrating parallel work streams.
