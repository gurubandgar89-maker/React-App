import os
import shutil
import tempfile
import logging
from pathlib import Path
from typing import Optional

import whisper
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from whisper.utils import get_writer

# --- Configuration ---
# 1. Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 2. Define upload and output directory
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
logging.info(f"Output directory created at: {UPLOAD_DIR.resolve()}")

# 3. Load the Whisper model once on startup
WHISPER_MODEL_SIZE = "base"
WHISPER_MODEL = None

try:
    logging.info(f"Loading Whisper model: {WHISPER_MODEL_SIZE}...")
    WHISPER_MODEL = whisper.load_model(WHISPER_MODEL_SIZE)
    logging.info(f"Whisper model '{WHISPER_MODEL_SIZE}' loaded successfully.")
except Exception as e:
    logging.error(f"FATAL: Error loading Whisper model: {e}")

app = FastAPI(
    title="Whisper Transcription Service",
    description="An API service for transcribing audio files using the local OpenAI Whisper model."
)

# --- CORS Configuration ---
origins = [
    "http://localhost",
    "http://localhost:8000",
    "http://localhost:5173",
    "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# --- END CORS Configuration ---


@app.post("/transcribe/")
async def transcribe_audio(
    audio_file: UploadFile = File(..., description="The audio file to transcribe (e.g., mp3, wav, m4a)."),
    language: Optional[str] = Form(None, description="Optional. Language code (e.g., 'en', 'fr'). Improves accuracy.")
):
    """
    Transcribes an uploaded audio file and saves the full text, SRT, and JSON output
    to the local 'uploads' directory.
    """
    if WHISPER_MODEL is None:
        raise HTTPException(status_code=503, detail="Service Unavailable: Whisper model failed to load.")

    # Sanitize the filename
    original_filename_stem = "".join(c for c in Path(audio_file.filename).stem if c.isalnum() or c in (' ', '_', '-')).strip()
    if not original_filename_stem:
        original_filename_stem = "transcription_output"

    temp_audio_path = None
    try:
        # 1. Save the uploaded file to a safe temporary location
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            shutil.copyfileobj(audio_file.file, tmp)
            temp_audio_path = tmp.name
        
        logging.info(f"File '{audio_file.filename}' uploaded to temporary path: {temp_audio_path}")

        # 2. Configure transcription options
        transcribe_options = {}
        if language:
            transcribe_options['language'] = language
        
        # KEY CHANGE: Set word_timestamps=True to enable word-level timing data
        transcribe_options['word_timestamps'] = True 
        logging.info(f"Transcription options: {transcribe_options}")

        # 3. Run the transcription
        logging.info("Starting transcription...")
        
        # Passing options including word_timestamps=True
        result = WHISPER_MODEL.transcribe(temp_audio_path, **transcribe_options)
        logging.info("Transcription completed.")
        
        logging.info(f">>> TRACEPOINT: Starting file write. Result keys received: {list(result.keys())}")
        
        # 4. Save the transcription results to the UPLOAD_DIR
        output_file_base_path = UPLOAD_DIR / original_filename_stem
        
        # Define writers for multiple formats
        writers = {
            "json": get_writer("json", UPLOAD_DIR),
            "srt": get_writer("srt", UPLOAD_DIR),
            "txt": get_writer("txt", UPLOAD_DIR),
        }

        # Write results for each format
        output_files = []
        for fmt, writer in writers.items():
            writer(result, str(output_file_base_path), {})
            output_files.append(f"{original_filename_stem}.{fmt}")
            logging.info(f"Saved {fmt} output to: {output_file_base_path}.{fmt}")

        # 5. Return the full result data, which includes detailed segment/word info
        return JSONResponse(content={
            "status": "success",
            "transcription_text": result.get("text", "Transcription not found."),
            "language_detected": result.get("language", "N/A"),
            "output_files_saved": output_files,
            "full_result": result
        })

    except Exception as e:
        logging.error(f"Transcription process failed: {e}")
        raise HTTPException(status_code=500, detail=f"Transcription process failed: {e}")

    finally:
        # 6. Clean up the temporary file
        if temp_audio_path and os.path.exists(temp_audio_path):
            os.unlink(temp_audio_path)
            logging.info(f"Cleaned up temporary file: {temp_audio_path}")
