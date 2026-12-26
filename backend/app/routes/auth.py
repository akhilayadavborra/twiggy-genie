
import hashlib
import json
import secrets
import sqlite3
import uuid

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter

from backend.app.schemas import EvalTokenRequest, EvalTokenResponse


router = APIRouter(prefix="/api/eval", tags=["Authentication"])

from backend.database import DATABASE_PATH as DB_PATH


def hash_token(token: str) -> str:
    """Return a SHA-256 hash of the token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@router.post("/token", response_model=EvalTokenResponse)
def create_eval_token(profile: EvalTokenRequest):
    user_id = str(uuid.uuid4())

    # Generate a secure random bearer token.
    token = secrets.token_urlsafe(32)
    token_hash = hash_token(token)

    now = datetime.now(timezone.utc)
    created_at = now.isoformat()
    expires_at = (now + timedelta(hours=24)).isoformat()

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        # Create a fresh user.
        connection.execute(
            """
            INSERT INTO users (
                id, diet, allergens_json, city,
                budget, delivery_address, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                profile.diet,
                json.dumps(profile.allergens),
                profile.city.strip(),
                profile.budget,
                profile.delivery_address,
                created_at,
            ),
        )

        # Store only the token hash.
        connection.execute(
            """
            INSERT INTO user_tokens (
                token_hash, user_id, created_at, expires_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (token_hash, user_id, created_at, expires_at),
        )

    return EvalTokenResponse(token=token)
