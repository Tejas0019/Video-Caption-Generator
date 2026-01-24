import os
import sys
from backend.utils import burn_subtitles

def test_rendering():
    # Find a video and srt in the project to test with
    test_video = None
    test_srt = None
    
    # Check uploads directory if it exists
    uploads_dir = os.path.join(os.getcwd(), "backend", "uploads")
    if os.path.exists(uploads_dir):
        for root, dirs, files in os.walk(uploads_dir):
            for file in files:
                if file.endswith((".mp4", ".mov", ".avi")):
                    test_video = os.path.join(root, file)
                if file.endswith(".srt"):
                    test_srt = os.path.join(root, file)
                if test_video and test_srt:
                    break
            if test_video and test_srt:
                break
                
    if not (test_video and test_srt):
        print("Could not find test video and srt files in backend/uploads.")
        print("Please upload a file via the web interface first to populate the uploads directory.")
        return

    output_path = os.path.join(os.path.dirname(test_video), f"test_rendered_{os.path.basename(test_video)}")
    
    print(f"Testing rendering with:")
    print(f"Video: {test_video}")
    print(f"SRT: {test_srt}")
    
    try:
        burn_subtitles(test_video, test_srt, output_path)
        print(f"Successfully rendered video to: {output_path}")
        if os.path.exists(output_path):
            print(f"File size: {os.path.getsize(output_path)} bytes")
    except Exception as e:
        print(f"Rendering failed: {e}")

if __name__ == "__main__":
    test_rendering()
