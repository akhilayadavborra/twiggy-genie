
import hashlib
import json
import secrets
import sqlite3
import uuid

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.app.dependencies import get_current_user
from backend.app.delivery import estimate_delivery
from backend.app.routes.restaurants import is_dish_compatible


router = APIRouter(prefix="/api/orders", tags=["Orders"])

from backend.database import DATABASE_PATH as DB_PATH

CONFIRMATION_LIFETIME_MINUTES = 10
EXPLICIT_CONFIRMATION_THRESHOLD = 2000

ORDER_TRANSITIONS = {
    "PLACED": "ACCEPTED",
    "ACCEPTED": "PREPARING",
    "PREPARING": "OUT_FOR_DELIVERY",
    "OUT_FOR_DELIVERY": "DELIVERED",
}

CANCELLABLE_STATUSES = {"PLACED", "ACCEPTED"}


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=20, max_length=200)
    user_confirmed: bool = False


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_cart_snapshot_hash(
    user_id,
    cart_id,
    restaurant_id,
    delivery_address,
    delivery_lat,
    delivery_lng,
    items,
):
    snapshot = {
        "user_id": user_id,
        "cart_id": cart_id,
        "restaurant_id": restaurant_id,
        "delivery_address": delivery_address,
        "delivery_lat": delivery_lat,
        "delivery_lng": delivery_lng,
        "items": items,
    }

    serialized = json.dumps(
        snapshot,
        sort_keys=True,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def get_order_context(connection, current_user):
    """Load and revalidate the authenticated user's current cart."""

    user_id = current_user["user_id"]

    cart = connection.execute(
        """
        SELECT
            carts.id,
            carts.restaurant_id,
            restaurants.name AS restaurant_name,
            restaurants.city AS restaurant_city,
            restaurants.lat AS restaurant_lat,
            restaurants.lng AS restaurant_lng,
            restaurants.is_open
        FROM carts
        LEFT JOIN restaurants
            ON restaurants.id = carts.restaurant_id
        WHERE carts.user_id = ?
        """,
        (user_id,),
    ).fetchone()

    if cart is None or cart["restaurant_id"] is None:
        raise HTTPException(status_code=400, detail="Your cart is empty.")

    if not cart["is_open"]:
        raise HTTPException(
            status_code=409,
            detail="This restaurant is closed and cannot accept orders.",
        )

    if (
        cart["restaurant_city"].strip().casefold()
        != current_user["city"].strip().casefold()
    ):
        raise HTTPException(
            status_code=409,
            detail="The restaurant is outside your registered city.",
        )

    if (
        current_user["delivery_address"] is None
        or current_user["delivery_lat"] is None
        or current_user["delivery_lng"] is None
    ):
        raise HTTPException(
            status_code=422,
            detail="Set your delivery address and coordinates before ordering.",
        )

    cart_rows = connection.execute(
        """
        SELECT
            cart_items.dish_id,
            cart_items.quantity,
            dishes.name AS dish_name,
            dishes.restaurant_id,
            dishes.veg_type,
            dishes.jain_friendly,
            dishes.allergens_json,
            dishes.price AS current_price,
            dishes.prep_minutes
        FROM cart_items
        JOIN dishes ON dishes.id = cart_items.dish_id
        WHERE cart_items.cart_id = ?
        ORDER BY cart_items.id
        """,
        (cart["id"],),
    ).fetchall()

    if not cart_rows:
        raise HTTPException(status_code=400, detail="Your cart is empty.")

    preview_items = []
    snapshot_items = []
    subtotal = 0
    maximum_prep_minutes = 0

    for dish in cart_rows:
        if dish["restaurant_id"] != cart["restaurant_id"]:
            raise HTTPException(
                status_code=409,
                detail="Your cart contains items from different restaurants.",
            )

        if not is_dish_compatible(dish, current_user):
            allergens = set(json.loads(dish["allergens_json"] or "[]"))
            conflicts = sorted(allergens.intersection(current_user["allergens"]))

            if conflicts:
                reason = (
                    f"{dish['dish_name']} contains restricted allergens: "
                    + ", ".join(conflicts)
                )
            else:
                reason = (
                    f"{dish['dish_name']} does not satisfy "
                    "your dietary restrictions."
                )

            raise HTTPException(status_code=422, detail=reason)

        quantity = dish["quantity"]
        unit_price = dish["current_price"]
        line_total = quantity * unit_price

        subtotal += line_total
        maximum_prep_minutes = max(
            maximum_prep_minutes,
            dish["prep_minutes"],
        )

        preview_items.append({
            "dish_id": dish["dish_id"],
            "dish_name": dish["dish_name"],
            "quantity": quantity,
            "unit_price": unit_price,
            "line_total": line_total,
        })

        snapshot_items.append({
            "dish_id": dish["dish_id"],
            "quantity": quantity,
            "unit_price": unit_price,
        })

    delivery = estimate_delivery(
        restaurant_lat=cart["restaurant_lat"],
        restaurant_lng=cart["restaurant_lng"],
        delivery_lat=current_user["delivery_lat"],
        delivery_lng=current_user["delivery_lng"],
        prep_minutes=maximum_prep_minutes,
    )

    delivery_fee = delivery["delivery_fee"]
    total = subtotal + delivery_fee

    snapshot_hash = create_cart_snapshot_hash(
        user_id=user_id,
        cart_id=cart["id"],
        restaurant_id=cart["restaurant_id"],
        delivery_address=current_user["delivery_address"],
        delivery_lat=current_user["delivery_lat"],
        delivery_lng=current_user["delivery_lng"],
        items=snapshot_items,
    )

    return {
        "cart": cart,
        "items": preview_items,
        "snapshot_hash": snapshot_hash,
        "subtotal": subtotal,
        "delivery": delivery,
        "delivery_fee": delivery_fee,
        "total": total,
        "maximum_prep_minutes": maximum_prep_minutes,
    }


def get_owned_order(connection, order_id, user_id):
    """Fetch an order only if it belongs to the authenticated user."""

    order = connection.execute(
        """
        SELECT
            orders.id,
            orders.user_id,
            orders.restaurant_id,
            restaurants.name AS restaurant_name,
            orders.status,
            orders.subtotal,
            orders.delivery_fee,
            orders.total,
            orders.delivery_address,
            orders.created_at,
            orders.updated_at
        FROM orders
        JOIN restaurants ON restaurants.id = orders.restaurant_id
        WHERE orders.id = ? AND orders.user_id = ?
        """,
        (order_id, user_id),
    ).fetchone()

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found.",
        )

    return order


def get_order_items(connection, order_id):
    rows = connection.execute(
        """
        SELECT dish_id, dish_name, quantity, unit_price
        FROM order_items
        WHERE order_id = ?
        ORDER BY id
        """,
        (order_id,),
    ).fetchall()

    return [dict(row) for row in rows]


def serialize_order(connection, order):
    result = dict(order)
    result["items"] = get_order_items(connection, result["id"])
    return result


@router.post("/preview")
def preview_order(current_user: dict = Depends(get_current_user)):
    """Generate an order preview without placing an order."""

    now = datetime.now(timezone.utc)
    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")
        context = get_order_context(connection, current_user)

        confirmation_id = secrets.token_urlsafe(32)
        confirmation_hash = hashlib.sha256(
            confirmation_id.encode("utf-8")
        ).hexdigest()

        expires_at = (
            now + timedelta(minutes=CONFIRMATION_LIFETIME_MINUTES)
        ).isoformat()

        connection.execute(
            """
            INSERT INTO order_confirmations (
                token_hash, user_id, cart_snapshot_hash,
                expires_at, consumed_at, created_at
            )
            VALUES (?, ?, ?, ?, NULL, ?)
            """,
            (
                confirmation_hash,
                current_user["user_id"],
                context["snapshot_hash"],
                expires_at,
                now.isoformat(),
            ),
        )

        connection.commit()

        cart = context["cart"]
        total = context["total"]

        return {
            "message": "Order preview generated. No order has been placed.",
            "restaurant": {
                "id": cart["restaurant_id"],
                "name": cart["restaurant_name"],
                "city": cart["restaurant_city"],
            },
            "items": context["items"],
            "subtotal": context["subtotal"],
            "delivery": context["delivery"],
            "delivery_fee": context["delivery_fee"],
            "total": total,
            "currency": "INR",
            "estimated_delivery_minutes": context["delivery"][
                "estimated_delivery_minutes"
            ],
            "confirmation_required": (
                total > EXPLICIT_CONFIRMATION_THRESHOLD
            ),
            "confirmation_reason": (
                "The total exceeds ₹2,000. Explicit user confirmation is required."
                if total > EXPLICIT_CONFIRMATION_THRESHOLD
                else "Explicit user confirmation is required before placing any order."
            ),
            "confirmation_id": confirmation_id,
            "confirmation_expires_at": expires_at,
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


@router.post("/place")
def place_order(
    request: PlaceOrderRequest,
    current_user: dict = Depends(get_current_user),
):
    """Place an order using a valid, unexpired, one-time confirmation."""

    if not request.user_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Explicit user approval is required before placing an order.",
        )

    now = datetime.now(timezone.utc)
    user_id = current_user["user_id"]

    confirmation_hash = hashlib.sha256(
        request.confirmation_id.encode("utf-8")
    ).hexdigest()

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        confirmation = connection.execute(
            """
            SELECT user_id, cart_snapshot_hash, expires_at, consumed_at
            FROM order_confirmations
            WHERE token_hash = ?
            """,
            (confirmation_hash,),
        ).fetchone()

        if confirmation is None:
            raise HTTPException(status_code=401, detail="Invalid confirmation ID.")

        if confirmation["user_id"] != user_id:
            raise HTTPException(
                status_code=403,
                detail="This confirmation ID belongs to another user.",
            )

        if confirmation["consumed_at"] is not None:
            raise HTTPException(
                status_code=409,
                detail="This confirmation ID has already been used.",
            )

        expires_at = datetime.fromisoformat(confirmation["expires_at"])

        if expires_at <= now:
            raise HTTPException(
                status_code=410,
                detail="This confirmation ID has expired. Preview your order again.",
            )

        context = get_order_context(connection, current_user)

        if context["snapshot_hash"] != confirmation["cart_snapshot_hash"]:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Your cart or delivery details changed after preview. "
                    "Please generate a new order preview."
                ),
            )

        order_id = str(uuid.uuid4())
        created_at = now.isoformat()

        connection.execute(
            """
            INSERT INTO orders (
                id, user_id, restaurant_id, status, subtotal,
                delivery_fee, total, delivery_address, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_id,
                user_id,
                context["cart"]["restaurant_id"],
                "PLACED",
                context["subtotal"],
                context["delivery_fee"],
                context["total"],
                current_user["delivery_address"],
                created_at,
                created_at,
            ),
        )

        for item in context["items"]:
            connection.execute(
                """
                INSERT INTO order_items (
                    order_id, dish_id, dish_name, quantity, unit_price
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    order_id,
                    item["dish_id"],
                    item["dish_name"],
                    item["quantity"],
                    item["unit_price"],
                ),
            )

        consumed = connection.execute(
            """
            UPDATE order_confirmations
            SET consumed_at = ?
            WHERE token_hash = ?
              AND user_id = ?
              AND consumed_at IS NULL
              AND expires_at > ?
            """,
            (created_at, confirmation_hash, user_id, created_at),
        )

        if consumed.rowcount != 1:
            raise HTTPException(
                status_code=409,
                detail="Confirmation could not be consumed. Please preview again.",
            )

        cart_id = context["cart"]["id"]

        connection.execute(
            "DELETE FROM cart_items WHERE cart_id = ?",
            (cart_id,),
        )

        connection.execute(
            """
            UPDATE carts
            SET restaurant_id = NULL, updated_at = ?
            WHERE id = ?
            """,
            (created_at, cart_id),
        )

        connection.commit()

        return {
            "message": "Order placed successfully.",
            "order": {
                "id": order_id,
                "status": "PLACED",
                "restaurant_id": context["cart"]["restaurant_id"],
                "restaurant_name": context["cart"]["restaurant_name"],
                "items": context["items"],
                "subtotal": context["subtotal"],
                "delivery_fee": context["delivery_fee"],
                "total": context["total"],
                "currency": "INR",
                "delivery_address": current_user["delivery_address"],
                "estimated_delivery_minutes": context["delivery"][
                    "estimated_delivery_minutes"
                ],
                "created_at": created_at,
            },
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


@router.get("")
def list_orders(current_user: dict = Depends(get_current_user)):
    """List orders belonging to the authenticated user."""

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                orders.id,
                orders.restaurant_id,
                restaurants.name AS restaurant_name,
                orders.status,
                orders.subtotal,
                orders.delivery_fee,
                orders.total,
                orders.delivery_address,
                orders.created_at,
                orders.updated_at
            FROM orders
            JOIN restaurants ON restaurants.id = orders.restaurant_id
            WHERE orders.user_id = ?
            ORDER BY orders.created_at DESC
            """,
            (current_user["user_id"],),
        ).fetchall()

        return {
            "orders": [
                serialize_order(connection, row)
                for row in rows
            ],
            "count": len(rows),
        }

    finally:
        connection.close()


@router.get("/{order_id}")
def get_order(
    order_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Retrieve one order belonging to the authenticated user."""

    connection = get_connection()

    try:
        order = get_owned_order(
            connection,
            order_id,
            current_user["user_id"],
        )

        return {"order": serialize_order(connection, order)}

    finally:
        connection.close()


@router.post("/{order_id}/simulate")
def simulate_order_status(
    order_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Advance an order by exactly one valid lifecycle transition."""

    now = datetime.now(timezone.utc).isoformat()
    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        order = get_owned_order(
            connection,
            order_id,
            current_user["user_id"],
        )

        current_status = order["status"]
        next_status = ORDER_TRANSITIONS.get(current_status)

        if next_status is None:
            raise HTTPException(
                status_code=409,
                detail=f"Order cannot advance from status {current_status}.",
            )

        connection.execute(
            """
            UPDATE orders
            SET status = ?, updated_at = ?
            WHERE id = ? AND user_id = ? AND status = ?
            """,
            (
                next_status,
                now,
                order_id,
                current_user["user_id"],
                current_status,
            ),
        )

        updated_order = get_owned_order(
            connection,
            order_id,
            current_user["user_id"],
        )

        connection.commit()

        return {
            "message": "Order status advanced.",
            "previous_status": current_status,
            "order": serialize_order(connection, updated_order),
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


@router.post("/{order_id}/cancel")
def cancel_order(
    order_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Cancel an order only before preparation begins."""

    now = datetime.now(timezone.utc).isoformat()
    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        order = get_owned_order(
            connection,
            order_id,
            current_user["user_id"],
        )

        if order["status"] not in CANCELLABLE_STATUSES:
            raise HTTPException(
                status_code=409,
                detail=(
                    "This order can no longer be cancelled. "
                    "Cancellation is allowed only while PLACED or ACCEPTED."
                ),
            )

        previous_status = order["status"]

        connection.execute(
            """
            UPDATE orders
            SET status = 'CANCELLED', updated_at = ?
            WHERE id = ? AND user_id = ? AND status = ?
            """,
            (
                now,
                order_id,
                current_user["user_id"],
                previous_status,
            ),
        )

        updated_order = get_owned_order(
            connection,
            order_id,
            current_user["user_id"],
        )

        connection.commit()

        return {
            "message": "Order cancelled successfully.",
            "previous_status": previous_status,
            "order": serialize_order(connection, updated_order),
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
