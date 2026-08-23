import os
from typing import Optional
from backend.app.config import settings

_gemini_client = None


def set_gemini_api_key(api_key: str):
    """Dynamically updates the Gemini API key and reinitializes the client."""
    global _gemini_client
    settings.GEMINI_API_KEY = api_key.strip()
    os.environ["GEMINI_API_KEY"] = api_key.strip()
    _gemini_client = None
    if api_key.strip():
        try:
            from google import genai
            _gemini_client = genai.Client(api_key=api_key.strip())
            print("[Gemini] Client dynamically reinitialized with new API key.")
        except Exception as e:
            print(f"[Gemini] Failed to initialize official GenAI client: {e}")
            _gemini_client = None


def get_gemini_client():
    """
    Initializes and returns the official Google GenAI client instance.
    Uses the new 'google-genai' SDK (`from google import genai`).
    Returns None if no API key is configured.
    """
    global _gemini_client
    
    api_key = settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    
    if _gemini_client is None:
        try:
            from google import genai
            _gemini_client = genai.Client(api_key=api_key.strip())
            print("[Gemini] Client successfully initialized.")
        except Exception as e:
            print(f"[Gemini] Failed to initialize official GenAI client: {e}")
            _gemini_client = None
            
    return _gemini_client


def is_llm_available() -> bool:
    """Returns True if the Gemini API key is configured."""
    return bool(settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY"))
