"""AI Vision Photo Steward: local FastAPI backend.

The browser uploads an image here; this server calls the AI Builders vision
model with the key from .env. The key never reaches the browser.
"""

import base64
import json
import os
import re
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

load_dotenv()

BASE_URL = "https://space.ai-builders.com/backend/v1"
MODEL = "gemini-3.8-flash"
MAX_BYTES = 10 * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
STATIC_DIR = Path(__file__).parent / "static"

PROMPT = """You are a photo-organizing assistant. Look at the image and reply with ONLY a JSON object:
{
  "category": "one short category, e.g. receipt, ID badge, whiteboard notes, document, screenshot, photo",
  "summary": "2-4 sentences summarizing the key text and content of the image",
  "tags": {"key": "value", ...},
  "filename": "suggested-new-filename-in-lowercase-kebab-case"
}
For "tags", extract the most useful structured fields for this kind of image
(e.g. for a receipt: merchant, date, total, currency; for a badge: name, organization, role;
for a whiteboard: topic, key_points). Use the language that appears in the image for
summary and tag values. Use YYYY-MM-DD for dates when known. The filename must have
no extension, use only a-z, 0-9 and hyphens, and include a date if one is visible."""

app = FastAPI(title="AI Vision Photo Steward")


def _token() -> str:
    token = os.getenv("AI_BUILDER_TOKEN")
    if not token:
        raise HTTPException(500, "AI_BUILDER_TOKEN is not set. Add it to .env (see .env.example).")
    return token


def _parse_json(text: str) -> dict:
    text = text.strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("no JSON object in model reply")
    return json.loads(match.group(0))


def _clean_filename(name: str, ext: str) -> str:
    stem = re.sub(r"[^a-z0-9-]+", "-", str(name).lower()).strip("-")
    stem = re.sub(r"-{2,}", "-", stem) or "image"
    return f"{stem[:80]}{ext}"


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...)):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(400, "Please upload a JPEG, PNG, WebP or GIF image.")
    data = await file.read()
    if not data:
        raise HTTPException(400, "The file is empty.")
    if len(data) > MAX_BYTES:
        raise HTTPException(400, "Image is larger than 10 MB.")

    data_uri = f"data:{file.content_type};base64,{base64.b64encode(data).decode()}"
    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": PROMPT},
                    {"type": "image_url", "image_url": {"url": data_uri}},
                ],
            }
        ],
        "response_format": {"type": "json_object"},
        # Gemini can spend a small budget on thinking and return nothing.
        "max_tokens": 4000,
    }

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{BASE_URL}/chat/completions",
                headers={"Authorization": f"Bearer {_token()}"},
                json=payload,
            )
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"Could not reach the model service: {exc.__class__.__name__}")

    if resp.status_code != 200:
        raise HTTPException(502, f"Model service returned {resp.status_code}: {resp.text[:300]}")

    try:
        content = resp.json()["choices"][0]["message"]["content"] or ""
        result = _parse_json(content)
    except (KeyError, IndexError, ValueError) as exc:
        raise HTTPException(502, f"Could not read the model's reply ({exc}).")

    ext = Path(file.filename or "").suffix.lower() or ".jpg"
    tags = result.get("tags") or {}
    if isinstance(tags, list):
        tags = {f"tag{i + 1}": t for i, t in enumerate(tags)}
    return {
        "category": result.get("category", ""),
        "summary": result.get("summary", ""),
        "tags": tags,
        "filename": _clean_filename(result.get("filename", "image"), ext),
        "original_filename": file.filename,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
