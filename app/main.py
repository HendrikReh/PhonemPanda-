"""German pronunciation trainer – FastAPI backend."""

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.assessment import assess_pronunciation
from app.words import WORD_LIST, get_categories

app = FastAPI(title="German Pronunciation Trainer", version="0.1.0")

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/words")
async def list_words(category: str | None = None):
    """Return the full word list, optionally filtered by category."""
    words = WORD_LIST
    if category:
        words = [w for w in words if w["category"] == category]
    return {"words": words, "total": len(words)}


@app.get("/api/categories")
async def list_categories():
    """Return all available word categories."""
    return {"categories": get_categories()}


@app.post("/api/assess")
async def assess(
    audio: UploadFile = File(...),
    word: str = Form(...),
):
    """Assess pronunciation of an uploaded audio file against the reference word."""
    if not audio.content_type or not audio.content_type.startswith(("audio/", "video/")):
        raise HTTPException(status_code=415, detail="Audio file required")

    audio_bytes = await audio.read()
    if len(audio_bytes) < 1000:
        raise HTTPException(status_code=400, detail="Audio too short – did the recording work?")

    result = assess_pronunciation(audio_bytes, word)
    if not result["success"]:
        raise HTTPException(status_code=422, detail=result.get("error", "Assessment failed"))

    return JSONResponse(content=result)
