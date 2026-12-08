"""
Module: main.py
Description: Main entry point for FastAPI backend server. Integrates authentication,
             external database simulation endpoints, persistent copied report endpoints,
             CORS middleware, and static file serving.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

# Import registered routers
from auth import auth_router
from external_database import external_router
from report import router as reports_router

app = FastAPI(
    title="ESS Multi-Sectoral Statistical Abstract API Platform",
    description="Backend API for organization-level simulation and persistent copied report generation.",
    version="1.0.0"
)

# Configure CORS for local development and iframe access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
# auth_router already has prefix="/api", so include it directly
app.include_router(auth_router)
app.include_router(external_router)
app.include_router(reports_router)

@app.get("/api/health")
def health_check():
    """Health check endpoint to verify backend status."""
    return {
        "status": "online",
        "service": "ESS Abstract API Platform",
        "version": "1.0.0"
    }

# Mount static frontend directory (serves index.html, report.html, static assets)
app.mount("/", StaticFiles(directory=".", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)