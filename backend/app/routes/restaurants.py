
import json
import sqlite3

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.app.dependencies import get_current_user


router = APIRouter(prefix="/api", tags=["Restaurants"])

from backend.database import DATABASE_PATH as DB_PATH


def is_dish_compatible(dish, user, veg_only=False):
    """Check whether a dish satisfies the user's dietary restrictions."""

    diet = user["diet"]
    allergens = set(user["allergens"])
    dish_allergens = set(json.loads(dish["allergens_json"] or "[]"))

    if allergens.intersection(dish_allergens):
        return False

    veg_type = dish["veg_type"]

    if diet == "veg" and veg_type != "veg":
        return False

    if diet == "jain":
        if veg_type != "veg" or not dish["jain_friendly"]:
            return False

    if diet == "eggetarian" and veg_type not in ("veg", "egg"):
        return False

    if veg_only and veg_type != "veg":
        return False

    return True


def get_dish_restriction_reasons(dish, user):
    """Explain why a dish is incompatible with the user's profile."""

    reasons = []

    dish_allergens = set(json.loads(dish["allergens_json"] or "[]"))
    user_allergens = set(user["allergens"])

    conflicting_allergens = sorted(dish_allergens.intersection(user_allergens))

    if conflicting_allergens:
        reasons.append(
            "Contains allergens: " + ", ".join(conflicting_allergens)
        )

    veg_type = dish["veg_type"]
    diet = user["diet"]

    if diet == "veg" and veg_type != "veg":
        reasons.append("Not suitable for a vegetarian diet.")

    elif diet == "jain":
        if veg_type != "veg":
            reasons.append("Not suitable for a Jain diet.")
        elif not dish["jain_friendly"]:
            reasons.append("Dish is not marked as Jain-friendly.")

    elif diet == "eggetarian" and veg_type not in ("veg", "egg"):
        reasons.append("Not suitable for an eggetarian diet.")

    return reasons


@router.get("/restaurants")
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    dish_query: str | None = Query(default=None, min_length=1, max_length=100),
    restaurant_query: str | None = Query(
        default=None,
        min_length=1,
        max_length=100,
    ),
    veg_only: bool = False,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    max_price: int | None = Query(default=None, gt=0),
    current_user: dict = Depends(get_current_user),
):
    """Search restaurants by name, location, cuisine, dish and menu filters."""

    selected_city = (city or current_user["city"]).strip()
    selected_cuisine = cuisine.strip() if cuisine else None
    selected_dish_query = dish_query.strip() if dish_query else None
    selected_restaurant_query = (
        restaurant_query.strip() if restaurant_query else None
    )

    if selected_dish_query == "":
        selected_dish_query = None

    if selected_restaurant_query == "":
        selected_restaurant_query = None

    price_limit = max_price if max_price is not None else current_user["budget"]

    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row

        query = """
            SELECT
                id,
                name,
                city,
                cuisine,
                rating,
                open_hours,
                is_open,
                price_band
            FROM restaurants
            WHERE LOWER(city) = LOWER(?)
        """

        parameters = [selected_city]

        if selected_restaurant_query:
            query += " AND LOWER(name) LIKE LOWER(?)"
            parameters.append(f"%{selected_restaurant_query}%")

        if selected_cuisine:
            query += " AND LOWER(cuisine) = LOWER(?)"
            parameters.append(selected_cuisine)

        if min_rating is not None:
            query += " AND rating >= ?"
            parameters.append(min_rating)

        query += " ORDER BY rating DESC, name ASC"

        restaurants = connection.execute(query, parameters).fetchall()

        results = []

        for restaurant in restaurants:
            dishes = connection.execute(
                """
                SELECT
                    id,
                    name,
                    veg_type,
                    jain_friendly,
                    allergens_json,
                    price,
                    prep_minutes,
                    rating
                FROM dishes
                WHERE restaurant_id = ?
                """,
                (restaurant["id"],),
            ).fetchall()

            eligible_dishes = [
                dish
                for dish in dishes
                if is_dish_compatible(dish, current_user, veg_only)
                and (
                    price_limit is None
                    or dish["price"] <= price_limit
                )
                and (
                    selected_dish_query is None
                    or selected_dish_query.casefold() in dish["name"].casefold()
                )
            ]

            if not eligible_dishes:
                continue

            results.append(
                {
                    "id": restaurant["id"],
                    "name": restaurant["name"],
                    "city": restaurant["city"],
                    "cuisine": restaurant["cuisine"],
                    "rating": restaurant["rating"],
                    "open_hours": restaurant["open_hours"],
                    "is_open": bool(restaurant["is_open"]),
                    "price_band": restaurant["price_band"],
                    "compatible_dish_count": len(eligible_dishes),
                    "minimum_eligible_dish_price": min(
                        dish["price"] for dish in eligible_dishes
                    ),
                }
            )

    return {
        "count": len(results),
        "filters": {
            "city": selected_city,
            "restaurant_query": selected_restaurant_query,
            "cuisine": selected_cuisine,
            "dish_query": selected_dish_query,
            "veg_only": veg_only,
            "min_rating": min_rating,
            "max_price": price_limit,
        },
        "restaurants": results,
    }


@router.get("/restaurants/{restaurant_id}/menu")
def get_restaurant_menu(
    restaurant_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Return a restaurant's full menu and compatibility information."""

    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row

        restaurant = connection.execute(
            """
            SELECT id, name, city, cuisine, rating, open_hours, is_open
            FROM restaurants
            WHERE id = ?
            """,
            (restaurant_id,),
        ).fetchone()

        if restaurant is None:
            raise HTTPException(
                status_code=404,
                detail="Restaurant not found.",
            )

        dishes = connection.execute(
            """
            SELECT
                id,
                name,
                veg_type,
                jain_friendly,
                spice_level,
                allergens_json,
                price,
                prep_minutes,
                rating
            FROM dishes
            WHERE restaurant_id = ?
            ORDER BY name ASC
            """,
            (restaurant_id,),
        ).fetchall()

    menu_items = []

    for dish in dishes:
        restriction_reasons = get_dish_restriction_reasons(
            dish,
            current_user,
        )

        menu_items.append(
            {
                "id": dish["id"],
                "name": dish["name"],
                "veg_type": dish["veg_type"],
                "jain_friendly": bool(dish["jain_friendly"]),
                "spice_level": dish["spice_level"],
                "allergens": json.loads(dish["allergens_json"] or "[]"),
                "price": dish["price"],
                "prep_minutes": dish["prep_minutes"],
                "rating": dish["rating"],
                "compatible": is_dish_compatible(dish, current_user),
                "restriction_reasons": restriction_reasons,
            }
        )

    return {
        "restaurant": {
            "id": restaurant["id"],
            "name": restaurant["name"],
            "city": restaurant["city"],
            "cuisine": restaurant["cuisine"],
            "rating": restaurant["rating"],
            "open_hours": restaurant["open_hours"],
            "is_open": bool(restaurant["is_open"]),
        },
        "menu_count": len(menu_items),
        "menu": menu_items,
    }
