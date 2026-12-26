
import hashlib
import sqlite3

from datetime import datetime, timezone
from pathlib import Path

from mcp.server.auth.provider import AccessToken, TokenVerifier


from backend.database import DATABASE_PATH as DB_PATH

COMMERCE_SCOPE = "twiggy:commerce"


class TwiggyTokenVerifier(TokenVerifier):
    """Verify Twiggy Commerce bearer tokens against the existing SQLite database."""

    async def verify_token(self, token: str) -> AccessToken | None:
        if not token or not token.strip():
            return None

        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

        try:
            with sqlite3.connect(DB_PATH) as connection:
                connection.row_factory = sqlite3.Row

                record = connection.execute(
                    """
                    SELECT
                        user_tokens.user_id,
                        user_tokens.expires_at
                    FROM user_tokens
                    JOIN users ON users.id = user_tokens.user_id
                    WHERE user_tokens.token_hash = ?
                    """,
                    (token_hash,),
                ).fetchone()

        except sqlite3.Error:
            return None

        if record is None:
            return None

        try:
            expires_at = datetime.fromisoformat(record["expires_at"])

            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)

            if expires_at <= datetime.now(timezone.utc):
                return None

            return AccessToken(
                token=token,
                client_id="twiggy-genie",
                scopes=[COMMERCE_SCOPE],
                expires_at=int(expires_at.timestamp()),
                subject=record["user_id"],
            )

        except (ValueError, TypeError):
            return None
