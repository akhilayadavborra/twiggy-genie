import json
import sqlite3
import uuid

from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.app.dependencies import get_current_user
from backend.app.routes.restaurants import is_dish_compatible


router = APIRouter(prefix="/api", tags=["Cart"])

from backend.database import DATABASE_PATH as DB_PATH


class AddCartItemRequest(BaseModel):
    dish_id: str = Field(min_length=1)
    quantity: int = Field(default=1, ge=1, le=99)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1, le=99)


def get_connection():
    """Create a SQLite connection with foreign-key enforcement enabled."""

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def get_cart_details(connection, user_id):
    """Return the authenticated user's cart and its items."""

    cart = connection.execute(
        """
        SELECT
            carts.id,
            carts.user_id,
            carts.restaurant_id,
            carts.created_at,
            carts.updated_at,
            restaurants.name AS restaurant_name
        FROM carts
        LEFT JOIN restaurants ON restaurants.id = carts.restaurant_id
        WHERE carts.user_id = ?
        """,
        (user_id,),
    ).fetchone()

    if cart is None:
        return None

    items = connection.execute(
        """
        SELECT
            cart_items.dish_id,
            dishes.name AS dish_name,
            dishes.veg_type,
            dishes.allergens_json,
            cart_items.quantity,
            cart_items.unit_price,
            dishes.restaurant_id,
            cart_items.quantity * cart_items.unit_price AS line_total
        FROM cart_items
        JOIN dishes ON dishes.id = cart_items.dish_id
        WHERE cart_items.cart_id = ?
        ORDER BY cart_items.id
        """,
        (cart["id"],),
    ).fetchall()

    item_list = [
        {
            "dish_id": item["dish_id"],
            "dish_name": item["dish_name"],
            "veg_type": item["veg_type"],
            "allergens": json.loads(item["allergens_json"] or "[]"),
            "quantity": item["quantity"],
            "unit_price": item["unit_price"],
            "line_total": item["line_total"],
        }
        for item in items
    ]

    subtotal = sum(item["line_total"] for item in item_list)

    return {
        "id": cart["id"],
        "restaurant_id": cart["restaurant_id"],
        "restaurant_name": cart["restaurant_name"],
        "items": item_list,
        "item_count": sum(item["quantity"] for item in item_list),
        "subtotal": subtotal,
        "updated_at": cart["updated_at"],
    }


@router.get("/cart")
def view_cart(current_user: dict = Depends(get_current_user)):
    """View the authenticated user's cart."""

    with get_connection() as connection:
        cart = get_cart_details(connection, current_user["user_id"])

    return {"cart": cart}


@router.post("/cart/items")
def add_cart_item(
    request: AddCartItemRequest,
    current_user: dict = Depends(get_current_user),
):
    """Add a compatible dish or increase its existing quantity."""

    now = datetime.now(timezone.utc).isoformat()
    user_id = current_user["user_id"]

    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")

        dish = connection.execute(
            """
            SELECT
                dishes.id,
                dishes.restaurant_id,
                dishes.name,
                dishes.veg_type,
                dishes.jain_friendly,
                dishes.allergens_json,
                dishes.price,
                restaurants.name AS restaurant_name,
                restaurants.is_open
            FROM dishes
            JOIN restaurants ON restaurants.id = dishes.restaurant_id
            WHERE dishes.id = ?
            """,
            (request.dish_id,),
        ).fetchone()

        if dish is None:
            raise HTTPException(
                status_code=404,
                detail="Dish not found.",
            )

        if not is_dish_compatible(dish, current_user):
            dish_allergens = set(
                json.loads(dish["allergens_json"] or "[]")
            )
            conflicting = sorted(
                dish_allergens.intersection(current_user["allergens"])
            )

            if conflicting:
                reason = (
                    "Dish contains your restricted allergens: "
                    + ", ".join(conflicting)
                )
            else:
                reason = "Dish does not satisfy your dietary restrictions."

            raise HTTPException(status_code=422, detail=reason)

        if not dish["is_open"]:
            raise HTTPException(
                status_code=409,
                detail="This restaurant is currently closed and cannot accept orders.",
            )

        cart = connection.execute(
            """
            SELECT id, restaurant_id
            FROM carts
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

        if cart is None:
            cart_id = str(uuid.uuid4())

            connection.execute(
                """
                INSERT INTO carts (
                    id, user_id, restaurant_id, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    cart_id,
                    user_id,
                    dish["restaurant_id"],
                    now,
                    now,
                ),
            )
        else:
            cart_id = cart["id"]

            existing_items = connection.execute(
                """
                SELECT COUNT(*)
                FROM cart_items
                WHERE cart_id = ?
                """,
                (cart_id,),
            ).fetchone()[0]

            if (
                existing_items > 0
                and cart["restaurant_id"] != dish["restaurant_id"]
            ):
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Your cart contains items from another restaurant. "
                        "Remove those items or clear your cart before switching."
                    ),
                )

            connection.execute(
                """
                UPDATE carts
                SET restaurant_id = ?, updated_at = ?
                WHERE id = ?
                """,
                (dish["restaurant_id"], now, cart_id),
            )

        connection.execute(
            """
            INSERT INTO cart_items (
                cart_id, dish_id, quantity, unit_price
            )
            VALUES (?, ?, ?, ?)
            ON CONFLICT(cart_id, dish_id)
            DO UPDATE SET
                quantity = cart_items.quantity + excluded.quantity,
                unit_price = excluded.unit_price
            """,
            (
                cart_id,
                dish["id"],
                request.quantity,
                dish["price"],
            ),
        )

        updated_cart = get_cart_details(connection, user_id)

    return {
        "message": "Item added to cart.",
        "cart": updated_cart,
    }


@router.patch("/cart/items/{dish_id}")
def update_cart_item(
    dish_id: str,
    request: UpdateCartItemRequest,
    current_user: dict = Depends(get_current_user),
):
    """Set the quantity of an existing item in the user's cart."""

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")

        cart = connection.execute(
            "SELECT id FROM carts WHERE user_id = ?",
            (current_user["user_id"],),
        ).fetchone()

        if cart is None:
            raise HTTPException(
                status_code=404,
                detail="Cart not found.",
            )

        result = connection.execute(
            """
            UPDATE cart_items
            SET quantity = ?
            WHERE cart_id = ? AND dish_id = ?
            """,
            (request.quantity, cart["id"], dish_id),
        )

        if result.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Dish not found in your cart.",
            )

        connection.execute(
            "UPDATE carts SET updated_at = ? WHERE id = ?",
            (now, cart["id"]),
        )

        updated_cart = get_cart_details(
            connection,
            current_user["user_id"],
        )

    return {
        "message": "Cart quantity updated.",
        "cart": updated_cart,
    }


@router.delete("/cart/items/{dish_id}")
def remove_cart_item(
    dish_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Remove one dish from the authenticated user's cart."""

    now = datetime.now(timezone.utc).isoformat()
    user_id = current_user["user_id"]

    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")

        cart = connection.execute(
            "SELECT id FROM carts WHERE user_id = ?",
            (user_id,),
        ).fetchone()

        if cart is None:
            raise HTTPException(
                status_code=404,
                detail="Cart not found.",
            )

        result = connection.execute(
            """
            DELETE FROM cart_items
            WHERE cart_id = ? AND dish_id = ?
            """,
            (cart["id"], dish_id),
        )

        if result.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Dish not found in your cart.",
            )

        remaining_items = connection.execute(
            """
            SELECT COUNT(*)
            FROM cart_items
            WHERE cart_id = ?
            """,
            (cart["id"],),
        ).fetchone()[0]

        if remaining_items == 0:
            connection.execute(
                """
                UPDATE carts
                SET restaurant_id = NULL, updated_at = ?
                WHERE id = ?
                """,
                (now, cart["id"]),
            )
        else:
            connection.execute(
                "UPDATE carts SET updated_at = ? WHERE id = ?",
                (now, cart["id"]),
            )

        updated_cart = get_cart_details(connection, user_id)

    return {
        "message": "Item removed from cart.",
        "cart": updated_cart,
    }


@router.delete("/cart")
def clear_cart(current_user: dict = Depends(get_current_user)):
    """Remove all items from the authenticated user's cart."""

    now = datetime.now(timezone.utc).isoformat()
    user_id = current_user["user_id"]

    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")

        cart = connection.execute(
            "SELECT id FROM carts WHERE user_id = ?",
            (user_id,),
        ).fetchone()

        if cart is None:
            return {
                "message": "Cart is already empty.",
                "cart": None,
            }

        connection.execute(
            "DELETE FROM cart_items WHERE cart_id = ?",
            (cart["id"],),
        )

        connection.execute(
            """
            UPDATE carts
            SET restaurant_id = NULL, updated_at = ?
            WHERE id = ?
            """,
            (now, cart["id"]),
        )

        updated_cart = get_cart_details(connection, user_id)

    return {
        "message": "Cart cleared.",
        "cart": updated_cart,
    }
