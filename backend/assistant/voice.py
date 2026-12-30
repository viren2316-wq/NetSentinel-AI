import io
import wave
import threading
import subprocess
import tempfile

from pathlib import Path
from fastapi import HTTPException


WHISPER_DIR = (
    Path.home()
    / ".local"
    / "share"
    / "netsentinel"
    / "whisper.cpp"
)

WHISPER_BIN = WHISPER_DIR / "build/bin/whisper-cli"

WHISPER_MODEL = WHISPER_DIR / "models/ggml-tiny.en.bin"

VOICE_LOCK = threading.Lock()

MAX_DURATION = 15
SAMPLE_RATE = 16000


def validate_audio(audio):

    try:

        with wave.open(io.BytesIO(audio), "rb") as wav:

            if (
                wav.getnchannels() != 1
                or wav.getsampwidth() != 2
                or wav.getframerate() != SAMPLE_RATE
                or wav.getcomptype() != "NONE"
            ):
                raise HTTPException(
                    status_code=400,
                    detail="Audio must be 16 kHz mono PCM WAV"
                )

            frames = wav.getnframes()
            duration = frames / SAMPLE_RATE

            if duration <= 0 or duration > MAX_DURATION:
                raise HTTPException(
                    status_code=400,
                    detail="Recording must be between 0 and 15 seconds"
                )

            if len(wav.readframes(frames)) != frames * 2:
                raise HTTPException(
                    status_code=400,
                    detail="Incomplete WAV recording"
                )

            return duration

    except (wave.Error, EOFError):

        raise HTTPException(
            status_code=400,
            detail="Invalid WAV audio"
        )


def transcribe_audio(audio):

    duration = validate_audio(audio)

    if not WHISPER_BIN.is_file() or not WHISPER_MODEL.is_file():

        raise HTTPException(
            status_code=503,
            detail="Local speech recognition is not configured"
        )

    if not VOICE_LOCK.acquire(blocking=False):

        raise HTTPException(
            status_code=503,
            detail="Voice recognition is already processing"
        )

    try:

        with tempfile.TemporaryDirectory(
            prefix="netsentinel-voice-"
        ) as directory:

            folder = Path(directory)

            input_file = folder / "recording.wav"
            output_base = folder / "transcript"

            input_file.write_bytes(audio)

            command = [
                str(WHISPER_BIN),
                "-m", str(WHISPER_MODEL),
                "-f", str(input_file),
                "-t", "2",
                "-l", "en",
                "-nt",
                "-otxt",
                "-of", str(output_base)
            ]

            try:

                subprocess.run(
                    command,
                    cwd=WHISPER_DIR,
                    capture_output=True,
                    timeout=45,
                    check=True
                )

            except subprocess.TimeoutExpired:

                raise HTTPException(
                    status_code=504,
                    detail="Speech recognition timed out"
                )

            except (subprocess.CalledProcessError, OSError):

                raise HTTPException(
                    status_code=503,
                    detail="Speech recognition failed"
                )

            output_file = folder / "transcript.txt"

            if not output_file.exists():
                raise HTTPException(
                    status_code=503,
                    detail="Transcription output missing"
                )

            transcript = " ".join(
                output_file.read_text(
                    encoding="utf-8"
                ).split()
            )

            if not transcript:
                raise HTTPException(
                    status_code=422,
                    detail="No speech detected"
                )

            return {
                "transcript": transcript,
                "duration_seconds": round(duration, 2),
                "model": "whisper-tiny.en",
                "processing": "local"
            }

    finally:

        VOICE_LOCK.release()