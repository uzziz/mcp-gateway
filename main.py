"""MCP Gateway — Secure proxy for Model Context Protocol servers.

Run:
    python main.py

Or with uvicorn:
    uvicorn main:app --host 0.0.0.0 --port 8080
"""

from __future__ import annotations

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import load_config
from database import close_db, init_db
from routes import health, keys, proxy, stats

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("mcp_gateway")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    cfg = load_config()
    await init_db(cfg.database.path)
    logger.info("MCP Gateway started on %s:%d", cfg.server.host, cfg.server.port)
    logger.info("Configured upstream servers: %s", [s.name for s in cfg.servers])
    yield
    await close_db()
    logger.info("MCP Gateway shut down")


app = FastAPI(
    title="MCP Gateway",
    description="Security, monitoring, and management proxy for MCP servers.",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS — allow dashboard frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routes
app.include_router(health.router)
app.include_router(keys.router)
app.include_router(stats.router)
app.include_router(proxy.router)


@app.get("/")
async def root():
    """Root redirect to health."""
    return {
        "name": "MCP Gateway",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/api/health",
    }


if __name__ == "__main__":
    import uvicorn

    cfg = load_config()
    uvicorn.run(
        "main:app",
        host=cfg.server.host,
        port=cfg.server.port,
        reload=False,
        log_level="info",
    )
