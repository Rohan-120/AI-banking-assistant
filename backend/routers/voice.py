from __future__ import annotations

from fastapi import APIRouter, File, UploadFile

from backend.schemas.voice import VoiceQueryResponse
from backend.services.rag_service import rag_service
from backend.voice.speech_service import speech_to_text_service


router = APIRouter(tags=["Voice"])


@router.post("/voice-query", response_model=VoiceQueryResponse)
async def voice_query(file: UploadFile = File(...)) -> VoiceQueryResponse:
    audio_bytes = await file.read()
    transcript = speech_to_text_service.transcribe(file.filename or "audio.wav", audio_bytes)
    answer, sources = rag_service.ask(transcript)
    return VoiceQueryResponse(transcribed_text=transcript, answer=answer, sources=sources)
