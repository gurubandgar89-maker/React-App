from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os, sys, tempfile, shutil, logging
import whisper
from whisper.utils import get_writer
import webbrowser

# ----------------------------
# Fix stdout/stderr for PyInstaller
# ----------------------------
if getattr(sys, 'frozen', False):
    import io
    if sys.stdout is None:
        sys.stdout = io.TextIOWrapper(io.BytesIO(), encoding='utf-8')
    if sys.stderr is None:
        sys.stderr = io.TextIOWrapper(io.BytesIO(), encoding='utf-8')

# ----------------------------
# Logging
# ----------------------------
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# ----------------------------
# Upload folder
# ----------------------------
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ----------------------------
# Load Whisper model
# ----------------------------
WHISPER_MODEL_SIZE = "base"
try:
    WHISPER_MODEL = whisper.load_model(WHISPER_MODEL_SIZE)
except Exception as e:
    logging.error(f"Error loading Whisper model: {e}")
    WHISPER_MODEL = None

# ----------------------------
# FastAPI app
# ----------------------------
app = FastAPI()

# ----------------------------
# CORS
# ----------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# ----------------------------
# React frontend mount
# ----------------------------
def get_build_path():
    if getattr(sys, 'frozen', False):
        return os.path.join(sys._MEIPASS, "build")  # PyInstaller EXE
    return os.path.join(os.path.dirname(__file__), "frontend_build")  # Normal Python

frontend_path = get_build_path()
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path, html=False), name="static")
else:
    logging.warning(f"React build folder not found at {frontend_path}")

# Serve index.html for frontend routes
@app.get("/", include_in_schema=False)
async def serve_index():
    index_file = os.path.join(frontend_path, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return JSONResponse({"detail": "Frontend not found"}, status_code=404)

@app.get("/{full_path:path}", include_in_schema=False)
async def serve_frontend(full_path: str):
    # Serve static files if exist
    file_path = os.path.join(frontend_path, full_path)
    if os.path.exists(file_path) and os.path.isfile(file_path):
        return FileResponse(file_path)
    # Otherwise fallback to index.html
    index_file = os.path.join(frontend_path, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return JSONResponse({"detail": "Frontend not found"}, status_code=404)

# ----------------------------
# Transcribe endpoint (POST only)
# ----------------------------
@app.post("/transcribe/")
async def transcribe_audio(
    audio_file: UploadFile = File(...),
    language: str = Form(None)
):
    if WHISPER_MODEL is None:
        raise HTTPException(status_code=503, detail="Whisper model not loaded")

    filename_stem = "".join(c for c in os.path.splitext(audio_file.filename)[0] if c.isalnum() or c in (' ', '_', '-')).strip() or "output"
    temp_audio = None
    try:
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            shutil.copyfileobj(audio_file.file, tmp)
            temp_audio = tmp.name

        options = {"word_timestamps": True}
        if language:
            options["language"] = language

        result = WHISPER_MODEL.transcribe(temp_audio, **options)

        output_file_base = os.path.join(UPLOAD_DIR, filename_stem)
        writers = {
            "json": get_writer("json", UPLOAD_DIR),
            "srt": get_writer("srt", UPLOAD_DIR),
            "txt": get_writer("txt", UPLOAD_DIR)
        }

        saved_files = []
        for fmt, writer in writers.items():
            writer(result, output_file_base, {})
            saved_files.append(f"{filename_stem}.{fmt}")

        return JSONResponse({
            "status": "success",
            "transcription_text": result.get("text", ""),
            "language_detected": result.get("language", ""),
            "output_files_saved": saved_files,
            "full_result": result
        })

    finally:
        if temp_audio and os.path.exists(temp_audio):
            os.unlink(temp_audio)

# ----------------------------
# Catch unknown POST requests
# ----------------------------
@app.post("/{full_path:path}")
async def catch_unknown_post(full_path: str):
    return JSONResponse({"detail": "Unknown POST endpoint"}, status_code=404)

# ----------------------------
# Run server
# ----------------------------
if __name__ == "__main__":
    import uvicorn

    port = 8000
    url = f"http://127.0.0.1:{port}"
    webbrowser.open(url)

    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info", access_log=False)
