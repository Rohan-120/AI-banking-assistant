from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path

import speech_recognition as sr
from fastapi import HTTPException, status


logger = logging.getLogger(__name__)


class SpeechToTextService:
    """Convert supported audio files into text using SpeechRecognition."""

    supported_extensions = {".wav", ".aiff", ".aif", ".flac"}

    def transcribe(self, filename: str, audio_bytes: bytes) -> str:
        if not audio_bytes:
            raise HTTPException(status_code=400, detail="Uploaded audio file is empty.")

        extension = Path(filename or "audio.wav").suffix.lower() or ".wav"
        if extension not in self.supported_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported audio format. Use WAV, AIFF, AIF, or FLAC.",
            )

        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=extension) as temp_file:
                temp_file.write(audio_bytes)
                temp_path = temp_file.name

            recognizer = sr.Recognizer()
            with sr.AudioFile(temp_path) as source:
                audio_data = recognizer.record(source)

            transcript = recognizer.recognize_google(audio_data)
            logger.info("Speech-to-text transcription completed successfully.")
            return transcript
        except sr.UnknownValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Speech could not be recognized from the uploaded audio.",
            ) from exc
        except sr.RequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Speech recognition service is unavailable right now.",
            ) from exc
        finally:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)


speech_to_text_service = SpeechToTextService()
