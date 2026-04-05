import os
import shutil
import uuid
import asyncio
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse

from utils import extract_audio, burn_subtitles
from whisper_service import transcribe_audio
from subtitle_service import generate_srt, generate_kinetic_srt

app = FastAPI(title="Caption Generator API")

# Enable CORS for frontend interaction
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directory to store uploaded and processed files
UPLOADS_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)

# Mount the uploads directory to serve files statically
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")

# Serve the frontend
@app.get("/", response_class=HTMLResponse)
async def get_index():
    frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "index.html")
    if os.path.exists(frontend_path):
        with open(frontend_path, "r", encoding="utf-8") as f:
            return f.read()
    return "Frontend not found. Please ensure frontend/index.html exists."

@app.get("/health")
async def health_check():
    from utils import find_ffmpeg_cmd
    try:
        cmd = find_ffmpeg_cmd()
        ffmpeg_status = f"found:{cmd}"
    except Exception as e:
        ffmpeg_status = f"missing:{e}"

    return {
        "status": "ok",
        "api_key_set": os.getenv("OPENAI_API_KEY") is not None,
        "ffmpeg_status": ffmpeg_status
    }

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Endpoint to upload audio or video, transcribe it, and return metadata for preview.
    """
    allowed_types = ["audio/", "video/"]
    allowed_extensions = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".mp4", ".mov", ".avi", ".mkv", ".webm", ".mpeg", ".mpg"}
    file_ext = os.path.splitext(file.filename)[1].lower()

    if not any(file.content_type.startswith(t) for t in allowed_types) and file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload audio or video.")

    # Create a unique session ID
    session_id = str(uuid.uuid4())
    session_dir = os.path.join(UPLOADS_DIR, session_id)
    os.makedirs(session_dir, exist_ok=True)

    input_filename = file.filename
    input_path = os.path.join(session_dir, input_filename)
    
    try:
        with open(input_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Determine if it's a video and needs audio extraction
        processing_path = input_path
        is_video = file.content_type.startswith("video/")
        
        if is_video:
            print(f"INFO: Video detected. Extracting audio from {file.filename}...", flush=True)
            try:
                # Run in thread to avoid blocking the event loop
                processing_path = await asyncio.to_thread(extract_audio, input_path)
                
                # Move extracted audio to session dir if it's not already there
                if os.path.dirname(processing_path) != session_dir:
                    new_audio_path = os.path.join(session_dir, os.path.basename(processing_path))
                    shutil.move(processing_path, new_audio_path)
                    processing_path = new_audio_path
            except Exception as e:
                print(f"ERROR: Audio extraction failed: {str(e)}", flush=True)
                raise HTTPException(status_code=500, detail=f"FFmpeg error: {str(e)}")

        # Transcribe with Whisper
        print(f"INFO: Transcribing {processing_path} with Whisper...", flush=True)
        try:
            # Run in thread to avoid blocking the event loop
            segments = await asyncio.to_thread(transcribe_audio, processing_path)
        except Exception as e:
            print(f"ERROR: Transcription failed: {str(e)}", flush=True)
            raise HTTPException(status_code=500, detail=f"Whisper API error: {str(e)}")

        # Generate SRT versions
        print("INFO: Generating SRT versions...", flush=True)
        standard_srt = generate_srt(segments)
        kinetic_srt = generate_kinetic_srt(segments)
        
        # Save Standard SRT to the session directory by default
        srt_filename = f"{os.path.splitext(input_filename)[0]}.srt"
        srt_path = os.path.join(session_dir, srt_filename)
        with open(srt_path, "w", encoding="utf-8") as f:
            f.write(standard_srt)

        # Save Kinetic SRT as well
        kinetic_filename = f"{os.path.splitext(input_filename)[0]}_kinetic.srt"
        kinetic_path = os.path.join(session_dir, kinetic_filename)
        with open(kinetic_path, "w", encoding="utf-8") as f:
            f.write(kinetic_srt)

        print(f"INFO: Successfully processed {input_filename}", flush=True)
        
        return {
            "session_id": session_id,
            "filename": input_filename,
            "srt_filename": srt_filename,
            "video_url": f"/uploads/{session_id}/{input_filename}" if is_video else None,
            "srt_url": f"/uploads/{session_id}/{srt_filename}",
            "standard_srt": standard_srt,
            "kinetic_srt": kinetic_srt
        }

    except HTTPException as e:
        print(f"ERROR: HTTP {e.status_code} - {e.detail}")
        return JSONResponse(status_code=e.status_code, content={"detail": e.detail})
    except Exception as e:
        print(f"ERROR: Unexpected error during upload: {str(e)}")
        import traceback
        traceback.print_exc()
        return JSONResponse(
            status_code=500, 
            content={"detail": f"Internal Server Error: {str(e)}"}
        )

@app.get("/render/{session_id}")
async def render_video(session_id: str, mode: str = "standard", font_size: float = 1.2, color: str = "white", font: str = "Outfit"):
    """
    Endpoint to burn subtitles into the video and return the resulting file.
    """
    session_dir = os.path.join(UPLOADS_DIR, session_id)
    if not os.path.exists(session_dir):
        raise HTTPException(status_code=404, detail="Session not found")

    # Find video and appropriate srt file
    files = os.listdir(session_dir)
    video_file = next((f for f in files if f.lower().endswith(('.mp4', '.mov', '.avi', '.mkv'))), None)
    
    # Choose SRT path based on mode
    srt_suffix = "_kinetic.srt" if mode == "kinetic" else ".srt"
    srt_file = next((f for f in files if f.lower().endswith(srt_suffix)), None)

    if not video_file or not srt_file:
        raise HTTPException(status_code=400, detail="Missing video or subtitle file in session")

    video_path = os.path.join(session_dir, video_file)
    srt_path = os.path.join(session_dir, srt_file)
    
    # Output name reflects mode and style to avoid cache issues if needed
    output_filename = f"captioned_{mode}.mp4"
    output_path = os.path.join(session_dir, output_filename)

    try:
        print(f"INFO: Rendering video for session {session_id} (Mode: {mode}, Size: {font_size}, Color: {color}, Font: {font})...", flush=True)
        await asyncio.to_thread(burn_subtitles, video_path, srt_path, output_path, font_size=font_size, color=color, font_name=font)
        
        return FileResponse(
            path=output_path,
            filename=output_filename,
            media_type="video/mp4"
        )
    except Exception as e:
        print(f"ERROR: Rendering failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Rendering error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
