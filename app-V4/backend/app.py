import os
import shutil
import tempfile
import logging
from pathlib import Path
from typing import Optional

import whisper
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from whisper.utils import get_writer

# --- Logging ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# --- Folders ---
BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
STATIC_DIR = BASE_DIR / "static"

logging.info(f"Uploads directory: {UPLOAD_DIR.resolve()}")
logging.info(f"Static directory: {STATIC_DIR.resolve()}")

# --- Load Whisper Model ---
WHISPER_MODEL_SIZE = "base"
try:
    logging.info(f"Loading Whisper model: {WHISPER_MODEL_SIZE}")
    WHISPER_MODEL = whisper.load_model(WHISPER_MODEL_SIZE)
    logging.info("Whisper model loaded successfully.")
except Exception as e:
    logging.error(f"Failed to load Whisper model: {e}")
    WHISPER_MODEL = None

# --- FastAPI App ---
app = FastAPI(title="Whisper Transcription Service")

# --- CORS for frontend/dev server ---
origins = ["http://localhost:5173", "http://localhost:8000", "*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Transcription API ---
@app.post("/transcribe/")
async def transcribe_audio(
    audio_file: UploadFile = File(...),
    language: Optional[str] = Form(None)
):
    if WHISPER_MODEL is None:
        raise HTTPException(status_code=503, detail="Whisper model not loaded")

    temp_audio_path = None
    try:
        # Save uploaded file to temporary location
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            shutil.copyfileobj(audio_file.file, tmp)
            temp_audio_path = tmp.name

        options = {"word_timestamps": True}
        if language:
            options["language"] = language

        result = WHISPER_MODEL.transcribe(temp_audio_path, **options)

        # Save outputs
        base_name = "".join(
            c for c in Path(audio_file.filename).stem if c.isalnum() or c in (" ", "_", "-")
        ).strip() or "transcription"

        writers = {
            "txt": get_writer("txt", UPLOAD_DIR),
            "srt": get_writer("srt", UPLOAD_DIR),
            "json": get_writer("json", UPLOAD_DIR)
        }

        output_files = []
        for fmt, writer in writers.items():
            writer(result, str(UPLOAD_DIR / base_name), {})
            output_files.append(f"{base_name}.{fmt}")

        return JSONResponse({
            "status": "success",
            "transcription_text": result.get("text", ""),
            "language_detected": result.get("language", ""),
            "output_files_saved": output_files,
            "full_result": result
        })

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if temp_audio_path and Path(temp_audio_path).exists():
            Path(temp_audio_path).unlink()

# --- GET fallback for /transcribe/ to avoid 405 when someone opens in browser ---
@app.get("/transcribe/")
async def transcribe_audio_get():
    return {"message": "This endpoint only accepts POST requests. Use the frontend to upload audio."}

# --- Serve React frontend ---
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")

# --- Fallback for React routing ---
@app.get("/{full_path:path}")
async def serve_react_app(full_path: str):
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    else:
        return JSONResponse({"error": "Frontend not found"}, status_code=404)
