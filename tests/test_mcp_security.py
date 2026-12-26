
import pytest

from mcp_server.tools import get_user_authorization


def test_mcp_requires_authenticated_access_token(monkeypatch):
    monkeypatch.setattr(
        "mcp_server.tools.get_access_token",
        lambda: None,
    )

    with pytest.raises(PermissionError):
        get_user_authorization()


def test_mcp_forwards_authenticated_bearer_token(monkeypatch):
    class FakeAccessToken:
        token = "test-user-token"

    monkeypatch.setattr(
        "mcp_server.tools.get_access_token",
        lambda: FakeAccessToken(),
    )

    headers = get_user_authorization()

    assert headers == {
        "Authorization": "Bearer test-user-token"
    }


def test_mcp_does_not_use_a_fallback_token(monkeypatch):
    monkeypatch.setattr(
        "mcp_server.tools.get_access_token",
        lambda: None,
    )

    with pytest.raises(PermissionError):
        get_user_authorization()
