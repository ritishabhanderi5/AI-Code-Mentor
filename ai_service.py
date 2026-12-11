"""Gemini AI service module for AI Code Mentor.

Provides a single reusable helper function to send text prompts to the Gemini
Developer API using the official Google Gen AI Python SDK (`google-genai`).
Never executes user-submitted code and never exposes the API key.
"""

import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors

# Load environment variables from the .env file in the project root
ENV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(dotenv_path=ENV_PATH)

# Current supported model on the Gemini Developer API
GEMINI_MODEL = "gemini-3.5-flash-lite"

# HTTP status codes that usually indicate a temporary Gemini service or rate-limit issue
TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}
MAX_ATTEMPTS = 2
RETRY_DELAY_SECONDS = 1.0

_client: genai.Client | None = None
_client_api_key: str | None = None


def _get_client(api_key: str) -> genai.Client:
    """Return the shared Gemini client instance for the active API key."""
    global _client, _client_api_key
    if _client is None or _client_api_key != api_key:
        _client = genai.Client(api_key=api_key)
        _client_api_key = api_key
    return _client


def _format_api_error(err: errors.APIError) -> str:
    """Format a safe, beginner-friendly message for Gemini API errors."""
    status_code = getattr(err, "code", None)
    if status_code == 429:
        return (
            "Gemini API error (temporary status 429): Rate limit reached. "
            "Please wait a few seconds and try again."
        )
    if status_code in TRANSIENT_STATUS_CODES:
        return (
            f"Gemini API error (temporary status {status_code}): The AI service is "
            "temporarily busy. Please wait a moment and try again."
        )
    if status_code:
        return (
            f"Gemini API error (status {status_code}). "
            "Please check your model or quota and try again."
        )
    return "Gemini API error occurred. Please check your API settings and try again."


def _get_api_key() -> str | None:
    """Read GEMINI_API_KEY from local .env/environment or Streamlit Cloud secrets."""
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key and api_key.strip() and api_key.strip() != "YOUR_API_KEY_HERE":
        return api_key.strip()
    try:
        import streamlit as st

        secret_val = st.secrets.get("GEMINI_API_KEY")
        if secret_val and str(secret_val).strip() and str(secret_val).strip() != "YOUR_API_KEY_HERE":
            return str(secret_val).strip()
    except Exception:
        pass
    return None


def generate_ai_response(prompt: str) -> str:
    """Send a text prompt to Gemini and return the generated text response."""
    if not isinstance(prompt, str) or not prompt.strip():
        return "Please enter a non-empty prompt before requesting an AI response."

    api_key = _get_api_key()
    if not api_key:
        return (
            "Error: GEMINI_API_KEY is not configured. "
            "Add your real API key to .env locally or Streamlit Secrets in deployment."
        )

    client = _get_client(api_key)

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
            )

            if response and getattr(response, "text", None):
                return response.text

            return "No response text was returned by the Gemini model. Please try again."

        except errors.APIError as err:
            status_code = getattr(err, "code", None)
            if status_code in TRANSIENT_STATUS_CODES and attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY_SECONDS)
                continue
            return _format_api_error(err)

        except (ConnectionError, TimeoutError, OSError):
            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY_SECONDS)
                continue
            return "Connection error: Could not reach the Gemini API. Please check your internet connection."

        except Exception:
            return "An unexpected error occurred while generating the AI response."

    return "Gemini API error: Temporary service issue. Please try again."
