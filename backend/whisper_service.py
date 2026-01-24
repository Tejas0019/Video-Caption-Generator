import os
import logging
from openai import OpenAI, OpenAIError
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
print("DEBUG: LOADED WHISPER SERVICE - VERSION 4 (SMALL MODEL + HINGLISH)", flush=True)

def transcribe_audio(audio_path: str) -> list:
    """
    Transcribes audio using OpenAI Whisper API and returns segments with timestamps.
    Falls back to local faster-whisper if OpenAI API fails (e.g., quota exceeded).
    """
    api_key = os.getenv("OPENAI_API_KEY")
    
    if api_key:
        try:
            logger.info("Attempting transcription with OpenAI API...")
            client = OpenAI(api_key=api_key)
            
            with open(audio_path, "rb") as audio_file:
                # Improved prompt for Hinglish: Providing examples instead of instructions
                prompt = "Hey mai bahut acchi hu. Mujhe ye kehna hai. Namaste, kaise ho aap? Kya chal raha hai?"
                response = client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    response_format="verbose_json",
                    timestamp_granularities=["word"],
                    language="hi", # Keep 'hi' to ensure it understands the phonemes
                    prompt=prompt
                )
            
            logger.info("OpenAI transcription successful.")
            # If word-level timestamps are requested, OpenAI returns them in 'words'
            # We want to return something consistent for subtitle_service
            return {
                "segments": response.segments,
                "words": getattr(response, 'words', [])
            }
        except OpenAIError as e:
            logger.error(f"OpenAI API error: {e}. Falling back to local transcription.")
        except Exception as e:
            logger.error(f"Unexpected error with OpenAI API: {e}. Falling back to local transcription.")
    else:
        logger.warning("OPENAI_API_KEY not set. Falling back to local transcription.")

    # Local transcription fallback
    try:
        from faster_whisper import WhisperModel
        # Using 'small' model for much better accuracy than base/tiny
        logger.info("Starting local transcription with faster-whisper (SMALL model v5)...")
        model = WhisperModel("small", device="cpu", compute_type="int8")
        
        # Guide the local model for Hinglish
        # We provide ACTUAL HINGLISH EXAMPLES in the prompt. This is the best way to bias Whisper.
        prompt = "Hey mai bahut acchi hu. Mujhe ye kehna hai. Namaste, kaise ho aap? Kya chal raha hai?"
        segments, info = model.transcribe(audio_path, beam_size=5, word_timestamps=True, initial_prompt=prompt, language="hi")
        
        result_segments = []
        all_words = []
        for segment in segments:
            print(f"DEBUG: Segment text: {segment.text}", flush=True)
            result_segments.append({
                "start": segment.start,
                "end": segment.end,
                "text": segment.text
            })
            if segment.words:
                for word in segment.words:
                    all_words.append({
                        "start": word.start,
                        "end": word.end,
                        "word": word.word
                    })
            
        logger.info("Local transcription successful.")
        return {
            "segments": result_segments,
            "words": all_words
        }
    except Exception as e:
        logger.error(f"Local transcription failed: {e}")
        raise RuntimeError(f"Transcription failed: Both OpenAI API and local fallback failed. Error: {e}")
