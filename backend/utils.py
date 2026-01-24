import ffmpeg
import os
import tempfile
import subprocess

def extract_audio(video_path: str) -> str:
    """
    Extracts audio from a video file using FFmpeg and saves it as an mp3.
    Returns the path to the extracted audio file.
    """
    # Create a temporary file for the audio
    temp_dir = tempfile.gettempdir()
    audio_path = os.path.join(temp_dir, f"{os.path.basename(video_path)}.mp3")
    
    # Check for local ffmpeg binary in the same directory as this script
    local_ffmpeg = os.path.join(os.path.dirname(__file__), "ffmpeg")
    ffmpeg_cmd = "ffmpeg"
    if os.path.exists(local_ffmpeg):
        ffmpeg_cmd = local_ffmpeg
        print(f"DEBUG: Using local FFmpeg binary at {local_ffmpeg}")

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
        subprocess.run(cmd, stdin=subprocess.DEVNULL, check=True)
        
        return audio_path
    except ffmpeg.Error as e:
        print(f"FFmpeg error: {e}")
        # If it fails, it might be due to no audio stream or invalid file
        raise Exception("Failed to extract audio. The file might be corrupted or have no audio stream.")

def burn_subtitles(video_path: str, srt_path: str, output_path: str, font_size: float = 18, color: str = "white", font_name: str = "Outfit") -> str:
    """
    Burns subtitles into the video using FFmpeg.
    """
    local_ffmpeg = os.path.join(os.path.dirname(__file__), "ffmpeg")
    ffmpeg_cmd = "ffmpeg"
    if os.path.exists(local_ffmpeg):
        ffmpeg_cmd = local_ffmpeg

    try:
        # Proper escaping for FFmpeg filters
        esc_srt_path = srt_path.replace(":", "\\:").replace("'", "'\\''")
        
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
        cmd = [
            ffmpeg_cmd, "-i", video_path,
            "-vf", f"subtitles='{esc_srt_path}':force_style='{style}'",
            output_path, "-y"
        ]
        subprocess.run(cmd, stdin=subprocess.DEVNULL, check=True)
        
        return output_path
    except ffmpeg.Error as e:
        print(f"FFmpeg error: {e}")
        raise Exception(f"Failed to burn subtitles. Ensure ffmpeg is installed.")
