
import json

from backend.app.routes.restaurants import (
    get_dish_restriction_reasons,
    is_dish_compatible,
)


def make_dish(
    veg_type="veg",
    allergens=None,
    jain_friendly=1,
):
    return {
        "veg_type": veg_type,
        "allergens_json": json.dumps(allergens or []),
        "jain_friendly": jain_friendly,
    }


def make_user(diet="veg", allergens=None):
    return {
        "diet": diet,
        "allergens": allergens or [],
    }


def test_peanut_allergy_rejects_peanut_dish():
    dish = make_dish(allergens=["peanut"])
    user = make_user(allergens=["peanut"])

    assert is_dish_compatible(dish, user) is False


def test_vegetarian_user_rejects_nonveg_dish():
    dish = make_dish(veg_type="nonveg")
    user = make_user(diet="veg")

    assert is_dish_compatible(dish, user) is False


def test_jain_user_rejects_non_jain_friendly_dish():
    dish = make_dish(jain_friendly=0)
    user = make_user(diet="jain")

    assert is_dish_compatible(dish, user) is False


def test_eggetarian_user_can_eat_egg_dish():
    dish = make_dish(veg_type="egg")
    user = make_user(diet="eggetarian")

    assert is_dish_compatible(dish, user) is True


def test_allergen_rejection_explains_the_reason():
    dish = make_dish(allergens=["peanut"])
    user = make_user(allergens=["peanut"])

    reasons = get_dish_restriction_reasons(dish, user)

    assert "Contains allergens: peanut" in reasons
