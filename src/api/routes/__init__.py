"""
API routes module.
Import and register all route modules here.
"""

from fastapi import APIRouter

from .weather import router as weather_router

# Create main API router
api_router = APIRouter(prefix="/api/v1")

# Register all workflow routers
api_router.include_router(weather_router)

# To add a new workflow API:
# 1. Create a new route file in this directory (e.g., my_workflow.py)
# 2. Import the router: from .my_workflow import router as my_workflow_router
# 3. Register it: api_router.include_router(my_workflow_router)

__all__ = ["api_router"]
