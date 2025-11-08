"""FastAPI server for Quiver Nodebook.

Provides HTTP API for:
- Listing available nodes
- Executing workflows
"""

from .api import app

__all__ = ["app"]
