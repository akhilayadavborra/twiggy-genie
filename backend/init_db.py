
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
from backend.database import DATABASE_PATH

DATABASE_DIR = DATABASE_PATH.parent


# --------------------------------------------------
# DATABASE SCHEMA
# --------------------------------------------------

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS restaurants (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    cuisine TEXT NOT NULL,
    description TEXT NOT NULL,
    lat REAL NOT NULL,
    lng REAL NOT NULL,
    rating REAL NOT NULL,
    open_hours TEXT NOT NULL,
    is_open INTEGER NOT NULL CHECK (is_open IN (0, 1)),
    price_band INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS dishes (
    id TEXT PRIMARY KEY,
    restaurant_id TEXT NOT NULL,
    name TEXT NOT NULL,
    veg_type TEXT NOT NULL
        CHECK (veg_type IN ('veg', 'egg', 'nonveg')),
    jain_friendly INTEGER NOT NULL
        CHECK (jain_friendly IN (0, 1)),
    spice_level INTEGER NOT NULL,
    allergens_json TEXT NOT NULL,
    price INTEGER NOT NULL,
    prep_minutes INTEGER NOT NULL,
    rating REAL NOT NULL,

    FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(id)
);

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    diet TEXT,
    allergens_json TEXT NOT NULL DEFAULT '[]',
    city TEXT,
    budget INTEGER,
    delivery_address TEXT,
    delivery_lat REAL,
    delivery_lng REAL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_tokens (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT,

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS carts (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE,
    restaurant_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,

    FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(id)
);

CREATE TABLE IF NOT EXISTS cart_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cart_id TEXT NOT NULL,
    dish_id TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price INTEGER NOT NULL,

    UNIQUE (cart_id, dish_id),

    FOREIGN KEY (cart_id)
        REFERENCES carts(id) ON DELETE CASCADE,

    FOREIGN KEY (dish_id)
        REFERENCES dishes(id)
);

CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    restaurant_id TEXT NOT NULL,
    status TEXT NOT NULL,
    subtotal INTEGER NOT NULL,
    delivery_fee INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL,
    delivery_address TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,

    FOREIGN KEY (user_id)
        REFERENCES users(id),

    FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(id)
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,
    dish_id TEXT NOT NULL,
    dish_name TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price INTEGER NOT NULL,

    FOREIGN KEY (order_id)
        REFERENCES orders(id) ON DELETE CASCADE,

    FOREIGN KEY (dish_id)
        REFERENCES dishes(id)
);

CREATE TABLE IF NOT EXISTS order_confirmations (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    cart_snapshot_hash TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    consumed_at TEXT,
    created_at TEXT NOT NULL,

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_restaurants_city
ON restaurants(city);

CREATE INDEX IF NOT EXISTS idx_dishes_restaurant
ON dishes(restaurant_id);

CREATE INDEX IF NOT EXISTS idx_orders_user
ON orders(user_id);

CREATE INDEX IF NOT EXISTS idx_orders_status
ON orders(status);
"""


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def load_json(filename):
    """Read a JSON dataset file."""
    path = DATA_DIR / filename

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def utc_now():
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def initialize_database():
    """Create database tables and import supplied data."""

    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        connection.execute("PRAGMA foreign_keys = ON;")

        # Create tables.
        connection.executescript(SCHEMA)

        # Safely add delivery coordinates to existing databases.
        user_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(users)")
        }

        if "delivery_lat" not in user_columns:
            connection.execute(
                "ALTER TABLE users ADD COLUMN delivery_lat REAL"
            )

        if "delivery_lng" not in user_columns:
            connection.execute(
                "ALTER TABLE users ADD COLUMN delivery_lng REAL"
            )

        # Insert restaurants.
        connection.executemany(
            """
            INSERT OR IGNORE INTO restaurants (
                id, name, city, cuisine, description,
                lat, lng, rating, open_hours,
                is_open, price_band
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    r["id"],
                    r["name"],
                    r["city"],
                    r["cuisine"],
                    r["description"],
                    r["lat"],
                    r["lng"],
                    r["rating"],
                    r["open_hours"],
                    int(r["is_open"]),
                    r["price_band"],
                )
                for r in restaurants
            ],
        )

        # Insert dishes.
        connection.executemany(
            """
            INSERT OR IGNORE INTO dishes (
                id, restaurant_id, name, veg_type,
                jain_friendly, spice_level,
                allergens_json, price,
                prep_minutes, rating
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    d["id"],
                    d["restaurant_id"],
                    d["name"],
                    d["veg_type"],
                    int(d["jain_friendly"]),
                    d["spice_level"],
                    json.dumps(d["allergens"]),
                    d["price"],
                    d["prep_minutes"],
                    d["rating"],
                )
                for d in dishes
            ],
        )

        connection.commit()

        # Verify imported records.
        restaurant_count = connection.execute(
            "SELECT COUNT(*) FROM restaurants"
        ).fetchone()[0]

        dish_count = connection.execute(
            "SELECT COUNT(*) FROM dishes"
        ).fetchone()[0]

        city_count = connection.execute(
            "SELECT COUNT(DISTINCT city) FROM restaurants"
        ).fetchone()[0]

        print("\n" + "=" * 45)
        print("TWIGGY GENIE DATABASE INITIALIZED")
        print("=" * 45)

        print(f"Database: {DATABASE_PATH}")
        print(f"Restaurants imported: {restaurant_count}")
        print(f"Dishes imported:      {dish_count}")
        print(f"Cities available:     {city_count}")

        print("\nDatabase verification:")

        if restaurant_count == len(restaurants):
            print("Restaurant count: PASS")
        else:
            print("Restaurant count: FAIL")

        if dish_count == len(dishes):
            print("Dish count: PASS")
        else:
            print("Dish count: FAIL")

        if city_count == 6:
            print("City count: PASS")
        else:
            print("City count: FAIL")

        if (
            restaurant_count != len(restaurants)
            or dish_count != len(dishes)
            or city_count != 6
        ):
            raise RuntimeError("Database verification failed.")

        print("\nDatabase setup completed successfully.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
