
import sqlite3
from pathlib import Path


DATABASE_PATH = (
    Path(__file__).resolve().parent
    / "storage"
    / "twiggy.db"
)


def migrate_delivery_location():
    """Safely add delivery coordinates to existing user records."""

    if not DATABASE_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DATABASE_PATH}"
        )

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        columns = {
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(users)"
            ).fetchall()
        }

        if "delivery_lat" not in columns:
            connection.execute(
                "ALTER TABLE users ADD COLUMN delivery_lat REAL"
            )
            print("Added users.delivery_lat")

        else:
            print("users.delivery_lat already exists")

        if "delivery_lng" not in columns:
            connection.execute(
                "ALTER TABLE users ADD COLUMN delivery_lng REAL"
            )
            print("Added users.delivery_lng")

        else:
            print("users.delivery_lng already exists")

        connection.commit()

        updated_columns = {
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(users)"
            ).fetchall()
        }

        if not {
            "delivery_lat",
            "delivery_lng",
        }.issubset(updated_columns):
            raise RuntimeError(
                "Delivery location migration verification failed."
            )

        print("\nDelivery location migration completed successfully.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    migrate_delivery_location()
