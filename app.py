"""
MT5 Multi-User Dashboard Backend for Render Deployment
FastAPI backend with WebSocket support for MT5 data streaming
"""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Dict, Optional
import json
import os

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import httpx

# Configuration
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "10000"))
NEXTJS_API_URL = os.getenv("NEXTJS_API_URL", "http://localhost:3000")
API_SECRET = os.getenv("API_SECRET", "your-secret-key-here")

STATIC_DIR = Path(__file__).parent / "static"

log = logging.getLogger("mt5_dashboard")
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)s  %(message)s")

# Store active connections
active_connections: Dict[str, WebSocket] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("MT5 Multi-User Dashboard started")
    yield
    log.info("MT5 Multi-User Dashboard shut down")


app = FastAPI(title="MT5 Multi-User Dashboard", lifespan=lifespan)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.websocket("/ws")
async def ws_endpoint(
    ws: WebSocket,
    user_id: str = Query(...),
    token: str = Query(...)
) -> None:
    """WebSocket endpoint for MT5 data streaming"""
    await ws.accept()
    log.info(f"WS client connected for user {user_id}")

    # Verify token (shared secret authentication)
    if token != API_SECRET:
        await ws.send_json({"type": "error", "message": "Invalid authentication"})
        await ws.close()
        return

    # Store connection
    active_connections[user_id] = ws

    try:
        # Fetch user's MT5 credentials from Next.js
        credentials = await get_user_mt5_credentials(user_id)
        if not credentials:
            await ws.send_json({
                "type": "error",
                "message": "No active MT5 terminal configured. Please configure your MT5 credentials in the Terminal Config tab."
            })
            await ws.close()
            return

        log.info(f"Retrieved credentials for user {user_id}: {credentials['mt5Login']}@{credentials['mt5Server']}")

        # Send initial success message
        await ws.send_json({
            "type": "init",
            "message": "Connected to MT5 backend",
            "account": {
                "login": credentials["mt5Login"],
                "server": credentials["mt5Server"]
            }
        })

        # Keep connection alive and send periodic updates
        # In production, this would connect to actual MT5 terminal
        # For now, we simulate the connection
        counter = 0
        while True:
            await asyncio.sleep(5)  # Send update every 5 seconds
            
            # Simulate MT5 data (replace with actual MT5 connection)
            counter += 1
            await ws.send_json({
                "type": "tick",
                "timestamp": int(asyncio.get_event_loop().time()),
                "account": {
                    "login": credentials["mt5Login"],
                    "server": credentials["mt5Server"],
                    "balance": 10000.0 + (counter * 10),
                    "equity": 10050.0 + (counter * 10),
                    "margin": 500.0,
                    "free_margin": 9550.0 + (counter * 10),
                    "currency": "USD"
                },
                "positions": [],
                "stats": {
                    "total_trades": 0,
                    "win_rate": 0,
                    "profit_factor": 0
                }
            })

    except WebSocketDisconnect:
        log.info(f"WS client disconnected for user {user_id}")
    except Exception as e:
        log.exception(f"WS loop crashed for user {user_id}: {e}")
        try:
            await ws.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
    finally:
        if user_id in active_connections:
            del active_connections[user_id]


async def get_user_mt5_credentials(user_id: str) -> Optional[dict]:
    """Fetch user's MT5 credentials from Next.js API"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{NEXTJS_API_URL}/api/mt5-terminals/active",
                headers={"X-API-Secret": API_SECRET}
            )
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                log.info(f"No active MT5 terminal for user {user_id}")
                return None
            else:
                log.error(f"Failed to fetch credentials: {response.status_code} - {response.text}")
                return None
    except Exception as e:
        log.error(f"Failed to fetch MT5 credentials: {e}")
        return None


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host=HOST, port=PORT, reload=False)
