
import hashlib
import json
import sqlite3

from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


from backend.database import DATABASE_PATH as DB_PATH

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    """Validate a bearer token and return its associated user profile."""

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    try:
        with sqlite3.connect(DB_PATH) as connection:
            connection.row_factory = sqlite3.Row

            user = connection.execute(
                """
                SELECT
                    users.id,
                    users.diet,
                    users.allergens_json,
                    users.city,
                    users.budget,
                    users.delivery_address,
                    users.delivery_lat,
                    users.delivery_lng,
                    user_tokens.expires_at
                FROM user_tokens
                JOIN users ON users.id = user_tokens.user_id
                WHERE user_tokens.token_hash = ?
                """,
                (token_hash,),
            ).fetchone()

    except sqlite3.Error as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service unavailable.",
        ) from error

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    expires_at = datetime.fromisoformat(user["expires_at"])

    if expires_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token has expired.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {
        "user_id": user["id"],
        "diet": user["diet"],
        "allergens": json.loads(user["allergens_json"]),
        "city": user["city"],
        "budget": user["budget"],
        "delivery_address": user["delivery_address"],
        "delivery_lat": user["delivery_lat"],
        "delivery_lng": user["delivery_lng"],
    }
