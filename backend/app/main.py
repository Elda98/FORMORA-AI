"""FORMORA AI backend -- FastAPI wrapper around the existing, verified
cv_engine pipeline (Phases 1-3). This layer adds no new CV logic: it
accepts a video upload, calls the real pipeline, and returns its real
output as JSON. It also serves the static frontend.
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import traceback
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "cv_engine"))

from app.core.pipeline import analyze_video  # noqa: E402

FRONTEND_DIR = REPO_ROOT / "frontend" / "public"
SAMPLE_VIDEOS_DIR = REPO_ROOT / "data" / "media" / "raw"
ALLOWED_SUFFIXES = {".mp4", ".webm", ".ogv", ".mov", ".avi"}
MAX_UPLOAD_BYTES = 300 * 1024 * 1024  # 300 MB

app = FastAPI(
    title="FORMORA AI API",
    description="AI-powered squat form coach -- real pose inference, tracking, rep counting, and form analysis.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # local demo only -- not a production security posture
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "formora-ai-backend"}


@app.post("/analyze")
async def analyze(video: UploadFile = File(...)):
    suffix = Path(video.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(400, f"Unsupported file type {suffix!r}. Allowed: {sorted(ALLOWED_SUFFIXES)}")

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir) / f"upload{suffix}"
        size = 0
        with open(tmp_path, "wb") as f:
            while chunk := await video.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise HTTPException(413, "File too large (max 300 MB for this local demo)")
                f.write(chunk)

        try:
            result = analyze_video(tmp_path)
        except Exception as e:
            # Real pipeline failures are reported honestly, never masked as a result.
            traceback.print_exc()
            raise HTTPException(500, f"Analysis failed: {type(e).__name__}: {e}") from e

    return result


# --- real sample videos (already-verified FORMORA test footage, data/media/) ---
if SAMPLE_VIDEOS_DIR.is_dir():
    app.mount("/samples", StaticFiles(directory=str(SAMPLE_VIDEOS_DIR)), name="samples")

# --- static frontend (mounted last: catch-all root) ---
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
