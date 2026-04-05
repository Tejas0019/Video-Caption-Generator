import os
import shutil
import uuid
import asyncio
import tempfile
import requests
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse

from vercel_blob import put, list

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

# Directory to store uploaded and processed files temporarily
UPLOADS_DIR = os.path.join(tempfile.gettempdir(), "uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)

# No need to mount since files are on Vercel Blob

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

        # Upload files to Vercel Blob
        video_url = None
        if is_video:
            with open(input_path, "rb") as f:
                blob_video = put(f"{session_id}/{input_filename}", f)
                video_url = blob_video.url

        with open(srt_path, "rb") as f:
            blob_srt = put(f"{session_id}/{srt_filename}", f)
            srt_url = blob_srt.url

        with open(kinetic_path, "rb") as f:
            blob_kinetic = put(f"{session_id}/{kinetic_filename}", f)
            kinetic_srt_url = blob_kinetic.url

        print(f"INFO: Successfully processed {input_filename}", flush=True)
        
        return {
            "session_id": session_id,
            "filename": input_filename,
            "srt_filename": srt_filename,
            "video_url": video_url,
            "srt_url": srt_url,
            "kinetic_srt_url": kinetic_srt_url,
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
    try:
        # List blobs for the session
        blobs = list(prefix=f"{session_id}/")
        
        # Find video blob
        video_blob = next((b for b in blobs if any(b['pathname'].endswith(ext) for ext in ['.mp4', '.mov', '.avi', '.mkv'])), None)
        if not video_blob:
            raise HTTPException(status_code=404, detail="Video file not found")
        
        # Find SRT blob based on mode
        srt_suffix = "_kinetic.srt" if mode == "kinetic" else ".srt"
        srt_blob = next((b for b in blobs if b['pathname'].endswith(srt_suffix)), None)
        if not srt_blob:
            raise HTTPException(status_code=404, detail="Subtitle file not found")
        
        # Download files to temp
        temp_video = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(video_blob['pathname'])[1])
        with requests.get(video_blob['url'], stream=True) as r:
            r.raise_for_status()
            for chunk in r.iter_content(chunk_size=8192):
                temp_video.write(chunk)
        temp_video_path = temp_video.name
        temp_video.close()
        
        temp_srt = tempfile.NamedTemporaryFile(delete=False, suffix='.srt', mode='w', encoding='utf-8')
        with requests.get(srt_blob['url']) as r:
            r.raise_for_status()
            temp_srt.write(r.text)
        temp_srt_path = temp_srt.name
        temp_srt.close()
        
        # Output path
        output_temp = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4')
        output_path = output_temp.name
        output_temp.close()
        
        try:
            print(f"INFO: Rendering video for session {session_id} (Mode: {mode}, Size: {font_size}, Color: {color}, Font: {font})...", flush=True)
            await asyncio.to_thread(burn_subtitles, temp_video_path, temp_srt_path, output_path, font_size=font_size, color=color, font_name=font)
            
            # Upload output to blob
            with open(output_path, 'rb') as f:
                blob_output = put(f"{session_id}/captioned_{mode}.mp4", f)
            
            return JSONResponse({"url": blob_output.url})
        finally:
            # Clean up temp files
            os.unlink(temp_video_path)
            os.unlink(temp_srt_path)
            os.unlink(output_path)
    
    except Exception as e:
        print(f"ERROR: Rendering failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Rendering error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
