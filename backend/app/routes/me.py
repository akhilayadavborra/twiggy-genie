
import sqlite3

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.app.dependencies import get_current_user


router = APIRouter(prefix="/api", tags=["User Profile"])

from backend.database import DATABASE_PATH as DB_PATH


class DeliveryLocationRequest(BaseModel):
    address: str = Field(min_length=5, max_length=300)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    city: str | None = Field(default=None, min_length=2, max_length=100)


@router.get("/me")
def get_my_profile(current_user: dict = Depends(get_current_user)):
    """Return the authenticated user's profile."""

    return {
        "message": "Authentication successful.",
        "profile": current_user,
    }


@router.put("/me/delivery-location")
def update_delivery_location(
    request: DeliveryLocationRequest,
    current_user: dict = Depends(get_current_user),
):
    """Update the authenticated user's delivery location and optional city."""

    address = request.address.strip()
    city = request.city.strip() if request.city else None

    if len(address) < 5:
        raise HTTPException(
            status_code=422,
            detail="Please provide a valid delivery address.",
        )

    if city is not None and len(city) < 2:
        raise HTTPException(
            status_code=422,
            detail="Please provide a valid city.",
        )

    try:
        with sqlite3.connect(DB_PATH) as connection:
            result = connection.execute(
                """
                UPDATE users
                SET
                    city = COALESCE(?, city),
                    delivery_address = ?,
                    delivery_lat = ?,
                    delivery_lng = ?
                WHERE id = ?
                """,
                (
                    city,
                    address,
                    request.latitude,
                    request.longitude,
                    current_user["user_id"],
                ),
            )

            if result.rowcount != 1:
                raise HTTPException(
                    status_code=404,
                    detail="User profile not found.",
                )

    except sqlite3.Error as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to update delivery location.",
        ) from error

    return {
        "message": "Delivery location updated successfully.",
        "delivery_location": {
            "city": city or current_user["city"],
            "address": address,
            "latitude": request.latitude,
            "longitude": request.longitude,
        },
    }
