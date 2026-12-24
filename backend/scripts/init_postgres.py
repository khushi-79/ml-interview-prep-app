"""Initialize a configured PostgreSQL database with the CoreCheck schema.

Set DATABASE_URL first, then run:
    python backend/scripts/init_postgres.py
"""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from config import DATABASE_URL
from storage.postgres import PostgresStorage


def main() -> None:
    storage = PostgresStorage(DATABASE_URL)
    storage.initialize_schema()
    print("Initialized CoreCheck PostgreSQL schema with pgvector.")


if __name__ == "__main__":
    main()
