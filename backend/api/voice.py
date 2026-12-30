from fastapi import APIRouter, Request, HTTPException

from starlette.concurrency import run_in_threadpool

from backend.assistant.voice import (
    transcribe_audio,
    WHISPER_BIN,
    WHISPER_MODEL
)


router = APIRouter(
    prefix="/api/assistant",
    tags=["Voice Assistant"]
)

MAX_UPLOAD_BYTES = 512 * 1024


@router.get("/voice/status")
def voice_status():

    return {
        "available": (
            WHISPER_BIN.is_file()
            and WHISPER_MODEL.is_file()
        ),
        "engine": "whisper.cpp",
        "model": "tiny.en",
        "processing": "local",
        "maximum_recording_seconds": 15
    }


@router.post("/transcribe")
async def voice_transcription(request: Request):

    content_type = request.headers.get(
        "content-type", ""
    ).split(";")[0].lower()

    if content_type not in {
        "audio/wav",
        "audio/x-wav"
    }:

        raise HTTPException(
            status_code=415,
            detail="Only WAV audio is supported"
        )

    audio = bytearray()

    async for chunk in request.stream():

        if len(audio) + len(chunk) > MAX_UPLOAD_BYTES:

            raise HTTPException(
                status_code=413,
                detail="Audio recording is too large"
            )

        audio.extend(chunk)

    return await run_in_threadpool(
        transcribe_audio,
        bytes(audio)
    )