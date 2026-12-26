
import os

import httpx

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.fastmcp import FastMCP


PORT = os.getenv("PORT", "8000")

COMMERCE_API_URL = os.getenv(
    "TWIGGY_COMMERCE_API_URL",
    f"http://127.0.0.1:{PORT}",
)

REQUEST_TIMEOUT_SECONDS = 15.0


def get_user_authorization() -> dict[str, str]:
    """Get the authenticated user's original Commerce API bearer token."""

    access_token = get_access_token()

    if access_token is None:
        raise PermissionError("Authentication is required.")

    return {
        "Authorization": f"Bearer {access_token.token}",
    }


async def commerce_api_request(
    method: str,
    path: str,
    params: dict | None = None,
    json_body: dict | None = None,
) -> dict:
    """Send an authenticated request to the Commerce API."""

    headers = get_user_authorization()

    async with httpx.AsyncClient(
        base_url=COMMERCE_API_URL,
        timeout=REQUEST_TIMEOUT_SECONDS,
    ) as client:
        response = await client.request(
            method,
            path,
            headers=headers,
            params=params,
            json=json_body,
        )

    if response.is_error:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text

        raise RuntimeError(
            f"Commerce API returned HTTP {response.status_code}: {detail}"
        )

    return response.json()


def register_restaurant_tools(mcp: FastMCP) -> None:
    """Register the eight required Twiggy Commerce MCP tools."""

    @mcp.tool()
    async def search_restaurants(
        city: str | None = None,
        cuisine: str | None = None,
        veg_only: bool = False,
        min_rating: float | None = None,
        max_price: int | None = None,
        dish_query: str | None = None,
        restaurant_query: str | None = None,
    ) -> dict:
        """Search restaurants by name, city, cuisine, dish and menu filters.

        Use restaurant_query for a restaurant's name.
        Use cuisine for a cuisine category.
        Use dish_query for a dish name.
        """

        params = {
            "city": city,
            "cuisine": cuisine,
            "veg_only": veg_only,
            "min_rating": min_rating,
            "max_price": max_price,
            "dish_query": dish_query,
            "restaurant_query": restaurant_query,
        }

        params = {
            key: value
            for key, value in params.items()
            if value is not None
        }

        return await commerce_api_request(
            "GET",
            "/api/restaurants",
            params=params,
        )

    @mcp.tool()
    async def get_menu(restaurant_id: str) -> dict:
        """Get a restaurant menu with dietary and allergen compatibility."""

        if not restaurant_id.strip():
            raise ValueError("Restaurant ID cannot be empty.")

        return await commerce_api_request(
            "GET",
            f"/api/restaurants/{restaurant_id}/menu",
        )

    @mcp.tool()
    async def add_to_cart(
        dish_id: str,
        quantity: int = 1,
    ) -> dict:
        """Add a compatible dish to the authenticated user's cart."""

        if not dish_id.strip():
            raise ValueError("Dish ID cannot be empty.")

        if quantity < 1 or quantity > 99:
            raise ValueError("Quantity must be between 1 and 99.")

        return await commerce_api_request(
            "POST",
            "/api/cart/items",
            json_body={
                "dish_id": dish_id,
                "quantity": quantity,
            },
        )

    @mcp.tool()
    async def view_cart() -> dict:
        """View the authenticated user's current cart and subtotal."""

        return await commerce_api_request(
            "GET",
            "/api/cart",
        )

    @mcp.tool()
    async def preview_order() -> dict:
        """Generate an order preview without placing the order.

        Returns the itemized total, delivery estimate, and temporary
        confirmation ID. The user must explicitly approve the preview.
        """

        return await commerce_api_request(
            "POST",
            "/api/orders/preview",
        )

    @mcp.tool()
    async def place_order(
        confirmation_id: str,
        user_confirmed: bool,
    ) -> dict:
        """Place an order after explicit approval of its preview."""

        if not confirmation_id.strip():
            raise ValueError("Confirmation ID cannot be empty.")

        if user_confirmed is not True:
            raise ValueError(
                "Explicit user approval is required before placing an order."
            )

        return await commerce_api_request(
            "POST",
            "/api/orders/place",
            json_body={
                "confirmation_id": confirmation_id,
                "user_confirmed": True,
            },
        )

    @mcp.tool()
    async def track_order(order_id: str) -> dict:
        """Retrieve the status and details of the authenticated user's order."""

        if not order_id.strip():
            raise ValueError("Order ID cannot be empty.")

        return await commerce_api_request(
            "GET",
            f"/api/orders/{order_id}",
        )

    @mcp.tool()
    async def cancel_order(order_id: str) -> dict:
        """Request cancellation of an eligible authenticated user's order.

        The Commerce API permits cancellation only while an order is
        PLACED or ACCEPTED. Orders already being prepared cannot be cancelled.
        """

        if not order_id.strip():
            raise ValueError("Order ID cannot be empty.")

        return await commerce_api_request(
            "POST",
            f"/api/orders/{order_id}/cancel",
        )
