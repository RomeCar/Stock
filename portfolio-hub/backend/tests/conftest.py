from __future__ import annotations

import os
import sys
from pathlib import Path

# Ensure the `app` package is importable when running pytest from anywhere.
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Isolate settings from any ambient .env
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_portfolio_hub.db")
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("JWT_SECRET", "test_secret_which_is_at_least_32_characters")
