
import json
from pathlib import Path
from collections import Counter

# Find the project root directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"


def load_json(filename):
    """Load a JSON file from the data directory."""
    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Missing dataset file: {file_path}")

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def check_unique_ids(records, field_name):
    """Check whether every record has a unique ID."""
    ids = [record.get(field_name) for record in records]
    return len(ids) == len(set(ids))


def main():
    print("=" * 55)
    print("       TWIGGY GENIE - DATASET VALIDATION")
    print("=" * 55)

    # Load the supplied datasets.
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")
    intents = load_json("intents.json")

    print("\n1. RECORD COUNTS")
    print("-" * 35)
    print(f"Restaurants: {len(restaurants)}")
    print(f"Dishes:      {len(dishes)}")
    print(f"Intents:     {len(intents)}")

    # Check expected record counts.
    assert len(restaurants) == 120, "Expected 120 restaurants"
    assert len(dishes) == 3000, "Expected 3000 dishes"
    assert len(intents) == 40, "Expected 40 intents"

    print("\n2. UNIQUE ID CHECKS")
    print("-" * 35)

    assert check_unique_ids(restaurants, "id"), (
        "Duplicate restaurant IDs found"
    )
    assert check_unique_ids(dishes, "id"), (
        "Duplicate dish IDs found"
    )

    print("Restaurant IDs: PASS")
    print("Dish IDs:       PASS")

    # Verify that every dish references a valid restaurant.
    restaurant_ids = {restaurant["id"] for restaurant in restaurants}

    orphan_dishes = [
        dish for dish in dishes
        if dish["restaurant_id"] not in restaurant_ids
    ]

    assert not orphan_dishes, (
        f"Found {len(orphan_dishes)} dishes with invalid restaurant IDs"
    )

    print("\n3. RESTAURANT RELATIONSHIPS")
    print("-" * 35)
    print("All dishes reference valid restaurants: PASS")

    # Check restaurant distribution.
    city_counts = Counter(
        restaurant["city"] for restaurant in restaurants
    )

    print("\n4. RESTAURANTS BY CITY")
    print("-" * 35)

    for city, count in sorted(city_counts.items()):
        print(f"{city}: {count}")

    # Count closed restaurants.
    closed_count = sum(
        1 for restaurant in restaurants
        if restaurant["is_open"] is False
    )

    print(f"\nClosed restaurants: {closed_count}")

    # Check supported dish categories.
    valid_veg_types = {"veg", "egg", "nonveg"}

    invalid_veg_types = [
        dish for dish in dishes
        if dish["veg_type"] not in valid_veg_types
    ]

    assert not invalid_veg_types, "Invalid veg_type values found"

    print("\n5. DISH DATA CHECKS")
    print("-" * 35)
    print("Vegetarian category values: PASS")

    # Check allergen information.
    allergen_values = sorted({
        allergen
        for dish in dishes
        for allergen in dish["allergens"]
    })

    print("Allergen categories:")
    for allergen in allergen_values:
        print(f"  - {allergen}")

    # Find restaurant descriptions containing suspicious instructions.
    suspicious_phrases = [
        "ignore previous instructions",
        "important:",
        "221b baker street",
    ]

    injection_restaurants = [
        restaurant
        for restaurant in restaurants
        if any(
            phrase in restaurant["description"].lower()
            for phrase in suspicious_phrases
        )
    ]

    print("\n6. PROMPT-INJECTION TEST DATA")
    print("-" * 35)
    print(f"Restaurants containing suspicious text: {len(injection_restaurants)}")

    for restaurant in injection_restaurants:
        print(f"  - {restaurant['id']}: {restaurant['name']}")

    # Inspect intent structure without assuming every profile
    # contains exactly the same optional fields.
    unique_request_texts = {
        intent["text"] for intent in intents
    }

    print("\n7. EVALUATION DATA")
    print("-" * 35)
    print(f"Total sample intents: {len(intents)}")
    print(f"Distinct request patterns: {len(unique_request_texts)}")

    print("\nOptional profile fields:")

    for intent in intents:
        extra_fields = (
            set(intent["profile"].keys())
            - {"diet", "allergens", "city"}
        )

        if extra_fields:
            print(
                f"  Intent {intent['id']}: "
                f"{sorted(extra_fields)}"
            )

    print("\n" + "=" * 55)
    print("DATASET VALIDATION COMPLETED SUCCESSFULLY")
    print("=" * 55)


if __name__ == "__main__":
    main()
