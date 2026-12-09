# AI Vision Photo Steward

FastAPI app (`main.py` + `static/index.html`): upload an image, get category, text summary, structured tags and a suggested filename from `gemini-3.8-flash` on AI Builders. Live at https://photo-steward-ai-training.ai-builders.space/ (repo: github.com/fionawang-ai-projects/photo-steward-ai-training, branch `main`).

## Key conventions

### No keys in the frontend
- `static/index.html` and any browser code must never contain a key or call the AI Builders API directly. The browser talks only to our own backend (`/api/analyze`).
- All model requests happen server-side in `main.py`.

### Backend uses `AI_BUILDER_TOKEN`
- The backend reads the key only from the `AI_BUILDER_TOKEN` environment variable (loaded from `.env` locally via `python-dotenv`). Never hardcode it.
- API base URL: `https://space.ai-builders.com/backend/v1` (OpenAI-compatible `/chat/completions`; images sent as `data:` URIs).
- Never print, log or echo the key. When a key must be moved between files, do it with a script, not by displaying it.

### Public repo exclusions
The GitHub repo is public. These must never be committed (all are in `.gitignore` and `.dockerignore`):
- `.env` (real key). Commit `.env.example` with a placeholder only.
- `.mcp.json` (contains the key for the ai-builders-coach MCP server).
- Private or test images: `lesson5_sample_cards/`, `test_images/`, and all `*.jpg *.jpeg *.png *.webp *.gif *.heic`.
- `.venv/`, `__pycache__/`, `.DS_Store`.

Before every push, check `git ls-files` and scan history for these files and for `sk_` strings. Commits use the GitHub no-reply email (set in this repo's git config), not a personal address.

### Deployment follows ai-builders-coach
- Follow the ai-builders-coach MCP server's deployment guide (`get_deployment_guide`) and API spec (`get_api_specification`); re-check them rather than relying on memory.
- `Dockerfile` must start the server with shell-form `CMD sh -c "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"`. Single process, single port, 256 MB RAM limit: keep `requirements.txt` lean.
- `AI_BUILDER_TOKEN` is injected by the platform at deploy time. Do not put it, or any other secret, in `env_vars`.
- Pushing to GitHub does not redeploy. Redeploy with `POST /v1/deployments` (same `service_name` `photo-steward-ai-training`, same repo; the repo cannot change for this service). Poll status until `HEALTHY`, then verify the public URL responds before reporting success.

## Run locally

```bash
uv run uvicorn main:app --host 127.0.0.1 --port 8000
```
