import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent

DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(BACKEND_DIR / "app.db")))
SCHEMA_PATH = PROJECT_DIR / "database" / "schema.sql"
SEED_PATH = PROJECT_DIR / "database" / "seed.sql"
SAMPLE_SKU_PATH = PROJECT_DIR / "data" / "sample-skus.json"
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", str(PROJECT_DIR / "output")))

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
