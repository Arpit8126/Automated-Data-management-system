import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from db.engine import engine
from db.models import Base
from config import DB_NAME


def create_tables():
    Base.metadata.create_all(bind=engine)
    print("[+] All tables created successfully.")


def create_readonly_role():
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT 1 FROM pg_roles WHERE rolname = 'readonly_user'")
        )
        if result.fetchone() is None:
            conn.execute(text("CREATE ROLE readonly_user WITH LOGIN PASSWORD 'readonly_pass'"))
            print("[+] Role 'readonly_user' created.")
        else:
            print("[*] Role 'readonly_user' already exists.")

        conn.execute(text(f"GRANT CONNECT ON DATABASE {DB_NAME} TO readonly_user"))
        conn.execute(text("GRANT USAGE ON SCHEMA public TO readonly_user"))
        conn.execute(
            text("GRANT SELECT ON ALL TABLES IN SCHEMA public TO readonly_user")
        )
        conn.execute(
            text(
                "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
                "GRANT SELECT ON TABLES TO readonly_user"
            )
        )
        conn.commit()
        print("[+] Read-only privileges granted.")


if __name__ == "__main__":
    create_tables()
    create_readonly_role()
    print("\n[+] Schema setup complete.")
