
from sqlalchemy import inspect, text
from database import engine


def migrate_cart():
    inspector = inspect(engine)

    columns = {
        column["name"]
        for column in inspector.get_columns("carts")
    }

    with engine.begin() as connection:
        if "user_id" not in columns:
            connection.execute(text(
                "ALTER TABLE carts ADD COLUMN user_id INTEGER"
            ))
            print("Added user_id column to carts")

        connection.execute(text("""
            CREATE INDEX IF NOT EXISTS ix_carts_user_id
            ON carts (user_id)
        """))

    print("Cart migration completed successfully!")


if __name__ == "__main__":
    migrate_cart()
