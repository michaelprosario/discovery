"""Database initialization script (MongoDB indexes)."""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv

load_dotenv()

from src.infrastructure.database.mongo_connection import (
    drop_database,
    get_database_name,
    init_db,
)


def main():
    """Create the indexes required by the application."""
    print(f"Initializing MongoDB database '{get_database_name()}'...")

    try:
        init_db()
        print("✓ Indexes created.")
    except Exception as e:
        print(f"✗ Error initializing database: {e}")
        sys.exit(1)


def reset_db():
    """Reset the database by dropping it and recreating indexes."""
    print(f"⚠️  WARNING: This will delete all data in the '{get_database_name()}' database!")
    confirm = input("Type 'yes' to confirm: ")

    if confirm.lower() != 'yes':
        print("Database reset cancelled.")
        return

    try:
        drop_database()
        print("✓ Database dropped.")
        init_db()
        print("✓ Database reset successfully!")
    except Exception as e:
        print(f"✗ Error resetting database: {e}")
        sys.exit(1)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Database initialization script")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset database (drop it and recreate indexes)"
    )

    args = parser.parse_args()

    if args.reset:
        reset_db()
    else:
        main()
