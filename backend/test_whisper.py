import os
import sys
from whisper_service import transcribe_audio

def test_fallback():
    # Force fallback by setting an invalid API key
    os.environ["OPENAI_API_KEY"] = "sk-invalid-key"
    
    # Check if there's any audio file in the current directory or backend to test
    # If not, we might need to skip the actual transcription or provide a dummy file
    test_file = "test_audio.wav"
    
    # Let's see if we can find an actual audio file in the project
    found_file = False
    for root, dirs, files in os.walk(".."):
        for file in files:
            if file.endswith((".mp3", ".wav", ".m4a", ".mp4")):
                test_file = os.path.join(root, file)
                found_file = True
                break
        if found_file: break
    
    if not found_file:
        print("No audio file found for testing. Please provide a path to an audio file.")
        return

    print(f"Testing transcription with file: {test_file}")
    try:
        segments = transcribe_audio(test_file)
        print("Transcription successful!")
        print(f"Number of segments: {len(segments)}")
        if segments:
            print(f"First segment: {segments[0]}")
    except Exception as e:
        print(f"Transcription failed: {e}")

if __name__ == "__main__":
    test_fallback()
