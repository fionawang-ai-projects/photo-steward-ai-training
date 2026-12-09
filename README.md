# AI Vision Photo Steward

Upload an image and get its category, a summary of its key text, structured tags and a suggested filename. Built with FastAPI and the AI Builders `gemini-3.8-flash` vision model.

All model calls happen on the server; the browser never sees the API key.

## Run locally

1. Copy `.env.example` to `.env` and put your `AI_BUILDER_TOKEN` in it.
2. Start the server:

   ```bash
   uv run uvicorn main:app --host 127.0.0.1 --port 8000
   ```

3. Open http://127.0.0.1:8000

## Deploy

The included `Dockerfile` serves the app on `$PORT` (default 8000). On ai-builders.space, `AI_BUILDER_TOKEN` is injected automatically.
