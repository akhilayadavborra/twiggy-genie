import pytest

from backend.app.agent import is_explicit_cart_addition


@pytest.mark.parametrize(
    "message",
    [
        "Find Paneer Biryani",
        "Search for Paneer Biryani",
        "Show me Paneer Biryani",
        "Check again",
        "Which restaurant serves Paneer Biryani?",
        "I want to order Paneer Biryani",
        "Can you recommend Paneer Biryani?",
        "Show me the menu",
    ],
)
def test_search_and_discovery_do_not_authorize_cart_addition(message):
    assert is_explicit_cart_addition(message) is False


@pytest.mark.parametrize(
    "message",
    [
        "Add Paneer Biryani to my cart",
        "Please add it to my cart",
        "Add one Paneer Biryani",
        "Put Paneer Biryani in my cart",
        "Yes, add one Paneer Biryani Special to my cart",
        "Sure, add Paneer Biryani to my cart",
        "Okay, put one Paneer Biryani in my cart",
        "Yes please add it to my cart",
    ],
)
def test_explicit_add_requests_authorize_cart_addition(message):
    assert is_explicit_cart_addition(message) is True


@pytest.mark.parametrize(
    "message",
    [
        "Don't add it to my cart",
        "Do not add Paneer Biryani",
        "I don't want to add anything",
        "Yes, don't add anything",
        "Sure, do not add it to my cart",
    ],
)
def test_negative_add_requests_do_not_authorize_cart_addition(message):
    assert is_explicit_cart_addition(message) is False