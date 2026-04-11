"""Vercel FastAPI entrypoint.

Re-exports the existing backend app from ``career-system/backend/api.py`` so
Vercel can auto-detect a supported FastAPI entrypoint at the project root.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


_BACKEND_API_PATH = Path(__file__).resolve().parent / "career-system" / "backend" / "api.py"
_SPEC = importlib.util.spec_from_file_location("skillmatch_backend_api", _BACKEND_API_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Could not load backend API module from {_BACKEND_API_PATH}")

_MODULE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MODULE
_SPEC.loader.exec_module(_MODULE)

app = _MODULE.app
