
import math


# Explicit estimation assumptions.
ROAD_DISTANCE_MULTIPLIER = 1.3
AVERAGE_DELIVERY_SPEED_KMH = 25
DELIVERY_FEE_BASE = 30


def calculate_distance_km(
    restaurant_lat: float,
    restaurant_lng: float,
    delivery_lat: float,
    delivery_lng: float,
) -> float:
    """Calculate straight-line distance using the Haversine formula."""

    earth_radius_km = 6371.0

    lat1 = math.radians(restaurant_lat)
    lat2 = math.radians(delivery_lat)

    delta_lat = math.radians(delivery_lat - restaurant_lat)
    delta_lng = math.radians(delivery_lng - restaurant_lng)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lng / 2) ** 2
    )

    central_angle = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a),
    )

    return earth_radius_km * central_angle


def estimate_delivery(
    restaurant_lat: float,
    restaurant_lng: float,
    delivery_lat: float,
    delivery_lng: float,
    prep_minutes: int,
) -> dict:
    """Estimate delivery distance, travel time, and delivery fee."""

    if prep_minutes < 0:
        raise ValueError("Preparation time cannot be negative.")

    straight_distance = calculate_distance_km(
        restaurant_lat,
        restaurant_lng,
        delivery_lat,
        delivery_lng,
    )

    estimated_road_distance = (
        straight_distance * ROAD_DISTANCE_MULTIPLIER
    )

    travel_minutes = math.ceil(
        estimated_road_distance
        / AVERAGE_DELIVERY_SPEED_KMH
        * 60
    )

    eta_minutes = prep_minutes + travel_minutes

    delivery_fee = DELIVERY_FEE_BASE + math.ceil(
        estimated_road_distance * 5
    )

    return {
        "straight_line_distance_km": round(straight_distance, 2),
        "estimated_road_distance_km": round(
            estimated_road_distance, 2
        ),
        "preparation_minutes": prep_minutes,
        "travel_minutes": travel_minutes,
        "estimated_delivery_minutes": eta_minutes,
        "delivery_fee": delivery_fee,
    }
