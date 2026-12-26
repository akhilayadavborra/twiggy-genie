from pathlib import Path
import os

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE_PATH = PROJECT_ROOT / "backend" / "storage" / "twiggy.db"

DATABASE_PATH = Path(
    os.getenv("TWIGGY_DB_PATH", str(DEFAULT_DATABASE_PATH))
).expanduser()

DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
