from urllib.error import URLError

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.assistant.investigator import investigate


router = APIRouter(
    prefix="/api/assistant",
    tags=["AI Assistant"]
)


class AssistantRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=800
    )

    incident_context: int | None = Field(
        default=None,
        ge=1,
        le=9999999999
    )


@router.get("/status")
def assistant_status():

    return {
        "assistant": "NetSentinel",
        "model": "llama3.2:3b",
        "mode": "read_only",
        "provider": "ollama",
        "endpoint": "configured",
        "incident_context": True
    }


@router.post("/chat")
def assistant_chat(request: AssistantRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question required"
        )

    try:

        return investigate(
            question,
            request.incident_context
        )

    except HTTPException:
        raise

    except (TimeoutError, URLError):

        raise HTTPException(
            status_code=503,
            detail="Local Ollama server unavailable or timed out"
        )

    except RuntimeError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        )