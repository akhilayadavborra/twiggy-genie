from pathlib import Path

# One database path shared by the API, agent, and MCP verifier.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE_PATH = PROJECT_ROOT / "backend" / "storage" / "twiggy.db"

import os

DATABASE_PATH = Path(
    os.getenv("TWIGGY_DB_PATH", str(DEFAULT_DATABASE_PATH))
).expanduser()

