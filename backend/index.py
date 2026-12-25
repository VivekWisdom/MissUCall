"""Where Vercel finds the API."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from missucall.api.app import app

__all__ = ["app"]
