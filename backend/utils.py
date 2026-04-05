import ffmpeg
import os
import tempfile
import subprocess
import shutil


def _ffmpeg_exec_ok(path: str) -> bool:
    """Check whether ffmpeg executable at a path can run and return version."""
    if not os.path.exists(path):
        return False

    try:
        result = subprocess.run([path, "-version"], capture_output=True, text=True, timeout=10)
        if result.returncode == 0 and "ffmpeg version" in result.stdout.lower():
            return True
        print(f"DEBUG: ffmpeg at {path} is invalid or not working, returncode={result.returncode}, stderr={result.stderr.strip()}")
        return False
    except Exception as e:
        print(f"DEBUG: ffmpeg exec check failed for {path}: {e}")
        return False


def find_ffmpeg_cmd() -> str:
    """Resolve the FFmpeg executable command path."""
    backend_folder = os.path.dirname(__file__)
    candidates = []

    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        candidates.append(system_ffmpeg)

    conda_prefix = os.environ.get("CONDA_PREFIX")
    if conda_prefix:
        candidates.append(os.path.join(conda_prefix, "Library", "bin", "ffmpeg.exe"))

    candidates.append(os.path.join(os.path.expanduser("~"), "anaconda3", "Library", "bin", "ffmpeg.exe"))
    candidates.append(os.path.join(backend_folder, "ffmpeg.exe"))
    candidates.append(os.path.join(backend_folder, "ffmpeg"))

    for candidate in candidates:
        if _ffmpeg_exec_ok(candidate):
            print(f"DEBUG: Using FFmpeg candidate: {candidate}")
            return candidate

    raise FileNotFoundError(
        "FFmpeg not found or not working. Please install FFmpeg with dependencies or place it in backend/ffmpeg(.exe)."
    )


def extract_audio(video_path: str) -> str:
    """
    Extracts audio from a video file using FFmpeg and saves it as an mp3.
    Returns the path to the extracted audio file.
    """
    # Create a temporary file for the audio
    temp_dir = tempfile.gettempdir()
    audio_path = os.path.join(temp_dir, f"{os.path.basename(video_path)}.mp3")
    
    ffmpeg_cmd = find_ffmpeg_cmd()

    try:
        # Check if file already exists
        if os.path.exists(audio_path):
            os.remove(audio_path)
            
        # extract audio
        # We use subprocess.run directly for better control over background execution
        cmd = [
            ffmpeg_cmd, "-i", video_path, 
            "-acodec", "libmp3lame", "-ac", "1", "-ar", "16k",
            audio_path, "-y"
        ]
        result = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if result.returncode != 0:
            raise Exception(f"FFmpeg command failed: returncode={result.returncode}; stderr={result.stderr.strip()}")

        return audio_path
    except FileNotFoundError as e:
        raise Exception("FFmpeg not found. Please install FFmpeg and make sure it is on PATH, or add a local 'backend/ffmpeg' binary.") from e
    except subprocess.CalledProcessError as e:
        raise Exception(f"FFmpeg command failed: {e}") from e
    except ffmpeg.Error as e:
        print(f"FFmpeg error: {e}")
        raise Exception("Failed to extract audio. The file might be corrupted or have no audio stream.") from e

def burn_subtitles(video_path: str, srt_path: str, output_path: str, font_size: float = 18, color: str = "white", font_name: str = "Outfit") -> str:
    """
    Burns subtitles into the video using FFmpeg.
    """
    ffmpeg_cmd = find_ffmpeg_cmd()

    try:
        # Proper escaping for FFmpeg subtitle filter, especially on Windows paths
        esc_srt_path = srt_path.replace("\\", "\\\\").replace(":", "\\:").replace("'", "'\\''")
        
        # Convert hex color and size for FFmpeg
        # FFmpeg uses ASS subtitle style: FontSize, PrimaryColour (&HAABBGGRR)
        # We use BGR format: &HBBGGRR
        color_map = {
            "white": "&HFFFFFF",
            "#fbbf24": "&H24BFFB", # Sunset Yellow
            "#F6E7CB": "&HCBE7F6", # Cream Beige
            "#DAD7FE": "&HFED7DA", # Lavender Blue
            "#DCEEE5": "&HE5EEDC", # Eucalyptus
            "#F2D6E3": "&HE3D6F2", # Blush Rose
            "#D9EEF2": "&HF2EED9", # Mist Blue
            "#F4DED2": "&HD2DEF4", # Soft Peach
            "#E6D9F2": "&HF2D9E6", # Lilac Mist
            "#F1D4D4": "&HD4D4F1", # Muted Coral
            "#E3EDD6": "&HD6EDE3", # Sage Olive
            "#F5DDEA": "&HEADDF5"  # Petal Pink
        }
        
        ffmpeg_color = color_map.get(color, "&HFFFFFF")

        # Scaling font size: Browser rem to FFmpeg pt
        # Assumes a base size, adjust as needed. 1rem ~ 24px in video context
        ass_font_size = int(font_size * 20) 

        style = f"FontSize={ass_font_size},PrimaryColour={ffmpeg_color},FontName={font_name},BorderStyle=1,Outline=1,Shadow=0"

        # Burn subtitles using subprocess for better stability
        filter_arg = f"subtitles='{esc_srt_path}':force_style='{style}'"
        cmd = [
            ffmpeg_cmd, "-i", video_path,
            "-vf", filter_arg,
            "-c:a", "copy",
            output_path, "-y"
        ]
        result = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if result.returncode != 0:
            raise Exception(f"FFmpeg command failed: returncode={result.returncode}; stderr={result.stderr.strip()}")

        return output_path
    except FileNotFoundError as e:
        raise Exception("FFmpeg not found. Please install FFmpeg and ensure it is on PATH, or add a local 'backend/ffmpeg' binary.") from e
    except subprocess.CalledProcessError as e:
        raise Exception(f"FFmpeg command failed: {e}") from e
    except ffmpeg.Error as e:
        print(f"FFmpeg error: {e}")
        raise Exception(f"Failed to burn subtitles. Ensure ffmpeg is installed.") from e
