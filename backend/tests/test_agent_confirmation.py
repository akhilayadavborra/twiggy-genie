from backend.app.agent import (
    normalize_confirmation_message,
    is_explicit_confirmation,
    is_explicit_decline,
)


def test_normalize_removes_internal_punctuation():
    assert (
        normalize_confirmation_message("No, don't place the order.")
        == "no don't place the order"
    )


def test_normalize_handles_extra_spaces_and_capitalization():
    assert (
        normalize_confirmation_message("  NO,   THANK YOU!  ")
        == "no thank you"
    )


# Explicit approval tests

def test_recognizes_clear_order_approval():
    assert is_explicit_confirmation("Yes, place the order.") is True


def test_recognizes_simple_yes():
    assert is_explicit_confirmation("Yes!") is True


def test_recognizes_proceed():
    assert is_explicit_confirmation("Please proceed.") is True


def test_does_not_treat_unclear_message_as_approval():
    assert is_explicit_confirmation("Yes, tell me more.") is False


# Explicit decline tests

def test_recognizes_no_dont_place_order():
    assert is_explicit_decline("No, don't place the order.") is True


def test_recognizes_simple_no():
    assert is_explicit_decline("No.") is True


def test_recognizes_no_thank_you():
    assert is_explicit_decline("No, thank you.") is True


def test_recognizes_dont_place_order():
    assert is_explicit_decline("Don't place the order.") is True


def test_recognizes_changed_mind():
    assert is_explicit_decline("I changed my mind.") is True


def test_does_not_treat_unrelated_message_as_decline():
    assert is_explicit_decline("Can you explain the delivery fee?") is False


def test_does_not_mistake_positive_intent_for_decline():
    assert is_explicit_decline("No, I do want to place the order.") is False