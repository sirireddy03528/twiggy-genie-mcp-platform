
from sqlalchemy import inspect, text

from database import engine, Base
import models


def migrate_database():
    # Create any missing tables
    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)
    existing_columns = {
        column["name"]
        for column in inspector.get_columns("users")
    }

    with engine.begin() as connection:

        if "allergens" not in existing_columns:
            connection.execute(text(
                "ALTER TABLE users ADD COLUMN allergens TEXT DEFAULT ''"
            ))
            print("Added allergens column")

        if "access_token" not in existing_columns:
            connection.execute(text(
                "ALTER TABLE users ADD COLUMN access_token TEXT"
            ))
            print("Added access_token column")

        connection.execute(text("""
            CREATE UNIQUE INDEX IF NOT EXISTS ix_users_access_token
            ON users (access_token)
        """))

    print("Database migration completed successfully!")


if __name__ == "__main__":
    migrate_database()
