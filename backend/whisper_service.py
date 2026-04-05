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

def transcribe_audio(audio_path: str) -> dict:
    """
    Transcribes audio using OpenAI Whisper API and returns segments with timestamps.
    Falls back to local faster-whisper if OpenAI API fails.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    whisper_language = os.getenv("WHISPER_LANGUAGE")
    prompt = os.getenv("WHISPER_PROMPT", "")

    if api_key:
        try:
            logger.info("Attempting transcription with OpenAI API...")
            client = OpenAI(api_key=api_key)

            with open(audio_path, "rb") as audio_file:
                request_kwargs = {
                    "model": "whisper-1",
                    "file": audio_file,
                    "response_format": "verbose_json",
                    "timestamp_granularities": ["word"],
                }
                if whisper_language:
                    request_kwargs["language"] = whisper_language
                if prompt:
                    request_kwargs["prompt"] = prompt

                response = client.audio.transcriptions.create(**request_kwargs)

            logger.info("OpenAI transcription successful.")
            return {
                "segments": getattr(response, "segments", []) or response.get("segments", []),
                "words": getattr(response, "words", []) or response.get("words", []),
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
        # Determine local model path if user specified it
        model_path = os.getenv("WHISPER_MODEL_PATH", "small")
        
        # Check if model_path is a local file/directory, if so, use local only
        if os.path.exists(model_path):
            local_files_only = True
            logger.info(f"Using local model at {model_path}")
        else:
            local_files_only = False
            logger.info(f"Downloading model '{model_path}' from Hugging Face")

        logger.info(f"Starting local transcription with faster-whisper (model={model_path}, local_files_only={local_files_only})...")

        model = WhisperModel(
            model_path,
            device="cpu",
            compute_type="int8",
            local_files_only=local_files_only,
        )

        transcribe_kwargs = {
            "beam_size": 5,
            "word_timestamps": True,
        }
        if whisper_language:
            transcribe_kwargs["language"] = whisper_language
        if prompt:
            transcribe_kwargs["initial_prompt"] = prompt

        segments, info = model.transcribe(
            audio_path,
            **transcribe_kwargs,
        )
        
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
        if "CERTIFICATE_VERIFY_FAILED" in str(e):
            raise RuntimeError(
                "Local transcription failed due to SSL certificate verification error when downloading model. "
                "Set WHISPER_MODEL_PATH to a local model archive or folder and WHISPER_MODEL_LOCAL_ONLY=true, "
                "or fix your machine CA certificates."
            ) from e
        raise RuntimeError(
            "Transcription failed: Both OpenAI API and local fallback failed. "
            "Ensure your internet has access to Hugging Face model hub and that OpenAI key is correct, "
            "or set WHISPER_MODEL_PATH to a local model and WHISPER_MODEL_LOCAL_ONLY=true. "
            f"Details: {e}"
        ) from e
