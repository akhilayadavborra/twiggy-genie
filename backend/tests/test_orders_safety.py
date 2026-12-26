
import pytest

from fastapi import HTTPException

from backend.app.routes import orders


class DummyConnection:
    def execute(self, *args, **kwargs):
        return None

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        pass


@pytest.mark.parametrize(
    ("total", "expected_confirmation_required"),
    [
        (1999, False),
        (2000, False),
        (2001, True),
        (2500, True),
    ],
)
def test_preview_confirmation_threshold(
    monkeypatch,
    total,
    expected_confirmation_required,
):
    context = {
        "cart": {
            "id": "test-cart",
            "restaurant_id": "R001",
            "restaurant_name": "Test Restaurant",
            "restaurant_city": "Bengaluru",
        },
        "items": [
            {
                "dish_id": "D0001",
                "dish_name": "Test Dish",
                "quantity": 1,
                "unit_price": total - 30,
                "line_total": total - 30,
            }
        ],
        "snapshot_hash": "test-snapshot",
        "subtotal": total - 30,
        "delivery": {
            "estimated_delivery_minutes": 20,
        },
        "delivery_fee": 30,
        "total": total,
    }

    monkeypatch.setattr(
        orders,
        "get_connection",
        lambda: DummyConnection(),
    )

    monkeypatch.setattr(
        orders,
        "get_order_context",
        lambda connection, current_user: context,
    )

    result = orders.preview_order(
        current_user={"user_id": "test-user"}
    )

    assert (
        result["confirmation_required"]
        is expected_confirmation_required
    )

    assert result["total"] == total

    assert result["confirmation_id"]


def test_order_cannot_be_placed_without_explicit_approval():
    request = orders.PlaceOrderRequest(
        confirmation_id="test-confirmation-id-123456",
        user_confirmed=False,
    )

    with pytest.raises(HTTPException) as error:
        orders.place_order(
            request=request,
            current_user={"user_id": "test-user"},
        )

    assert error.value.status_code == 400
    assert "Explicit user approval" in error.value.detail
