# MT5 Backend for Render

This is the Python FastAPI backend for the MT5 trading journal dashboard, deployed on Render.

## Files

- `app.py` - Main FastAPI application with WebSocket support
- `requirements.txt` - Python dependencies
- `.env.example` - Example environment variables
- `static/` - Static files (index.html)

## Environment Variables

Set these in your Render dashboard:

- `PORT` - `10000` (Render sets this automatically)
- `NEXTJS_API_URL` - Your Next.js frontend URL (e.g., `http://localhost:3000` for local)
- `API_SECRET` - Your API secret key (must match your local .env)

## Endpoints

- `GET /` - Landing page
- `GET /health` - Health check
- `GET /static/*` - Static files
- `WS /ws` - WebSocket endpoint for MT5 data streaming

## Deployment

This backend is deployed on Render. See the main project documentation for deployment instructions.
