import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "storage" / "twiggy.db"

def main():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    print("\n========== DATABASE VERIFICATION ==========\n")

    # Check restaurant sample
    restaurant = connection.execute(
        "SELECT * FROM restaurants WHERE id = ?",
        ("R001",)
    ).fetchone()

    print("Restaurant R001:")
    print(dict(restaurant) if restaurant else "NOT FOUND")

    # Check dish sample
    dish = connection.execute(
        "SELECT * FROM dishes WHERE id = ?",
        ("D0001",)
    ).fetchone()

    print("\nDish D0001:")
    print(dict(dish) if dish else "NOT FOUND")

    # Check dishes belonging to R001
    dish_count = connection.execute(
        "SELECT COUNT(*) FROM dishes WHERE restaurant_id = ?",
        ("R001",)
    ).fetchone()[0]

    print(f"\nDishes belonging to R001: {dish_count}")

    # Check closed restaurants
    closed_count = connection.execute(
        "SELECT COUNT(*) FROM restaurants WHERE is_open = 0"
    ).fetchone()[0]

    print(f"Closed restaurants: {closed_count}")

    # Check foreign-key integrity
    foreign_key_errors = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    print(
        "Foreign-key integrity:",
        "PASS" if not foreign_key_errors else "FAIL"
    )

    connection.close()

    if not restaurant or not dish or dish_count != 25:
        raise RuntimeError("Database verification failed.")

    if foreign_key_errors:
        raise RuntimeError("Foreign-key errors detected.")

    print("\nDATABASE VERIFICATION PASSED")

if __name__ == "__main__":
    main()