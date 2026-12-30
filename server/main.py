from __future__ import annotations

import os
import re

import httpx
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from learning_loop import init_db, latest_metrics, propose_improvement, record_feedback, record_task
from research import search_pubmed, search_trials
from agent import local_model_reply

app = FastAPI(
    title="ORION API",
    version="0.1.0",
    description="Private research assistant API. Keep this service behind a trusted network or authenticated gateway.",
)

origins = [value.strip() for value in os.getenv(
    "ORION_ALLOWED_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500"
).split(",") if value.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.on_event("startup")
def startup() -> None:
    init_db()


class VoiceRequest(BaseModel):
    transcript: str = Field(min_length=1, max_length=2000)


class FeedbackRequest(BaseModel):
    task_id: str
    rating: int = Field(ge=1, le=5)
    correction: str = Field(default="", max_length=4000)


class ResearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=300)
    limit: int = Field(default=5, ge=1, le=10)


def _research_intent(text: str) -> tuple[str, str] | None:
    cleaned = text.strip()
    patterns = [
        ("pubmed", r"(?:search\s+)?pubmed\s+(?:for\s+)?(.+)$"),
        ("trials", r"(?:search\s+)?(?:clinical\s+)?trials?\s+(?:for\s+)?(.+)$"),
    ]
    for source, pattern in patterns:
        match = re.search(pattern, cleaned, flags=re.IGNORECASE)
        if match:
            return source, match.group(1).strip()
    return None


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "name": "ORION", "version": app.version, "metrics": latest_metrics()}


@app.post("/api/voice")
async def voice(request: VoiceRequest) -> dict[str, Any]:
    text = request.transcript.strip()
    lowered = text.lower()
    research_intent = _research_intent(text)
    research: list[dict[str, Any]] = []

    if research_intent:
        source, query = research_intent
        try:
            research = await (
                search_pubmed(query) if source == "pubmed" else search_trials(query)
            )
        except (ValueError, httpx.HTTPError) as error:
            raise HTTPException(status_code=502, detail=f"Research provider error: {error}") from error
        response = f"Found {len(research)} records from {('PubMed' if source == 'pubmed' else 'ClinicalTrials.gov')}. I kept the source links with each result."
    elif "status" in lowered:
        metrics = latest_metrics()
        response = (
            f"ORION is running. I have recorded {metrics['tasks']} tasks and "
            f"{metrics['feedback']} ratings. Average rating: {metrics['average_rating']}."
        )
    elif "improve" in lowered or "self improve" in lowered:
        result = propose_improvement()
        response = result["proposal"]
    elif "help" in lowered:
        response = "Try: status; search PubMed for a topic; find clinical trials for a topic; propose improvement."
    else:
        try:
            response = await local_model_reply(text, research)
        except httpx.HTTPError:
            response = None
        if not response:
            response = (
                "The local language model is not configured or reachable. "
                "Set ORION_OLLAMA_URL and ORION_OLLAMA_MODEL in the private server environment. "
                "I can still route PubMed and clinical-trial searches and track feedback."
            )

    task_id = record_task(text, response)
    return {"task_id": task_id, "response": response, "research": research}


@app.post("/api/research/pubmed")
async def pubmed(request: ResearchRequest) -> dict[str, Any]:
    try:
        records = await search_pubmed(request.query, request.limit)
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"PubMed request failed: {error}") from error
    return {"source": "PubMed", "records": records}


@app.post("/api/research/trials")
async def trials(request: ResearchRequest) -> dict[str, Any]:
    try:
        records = await search_trials(request.query, request.limit)
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"ClinicalTrials.gov request failed: {error}") from error
    return {"source": "ClinicalTrials.gov", "records": records}


@app.post("/api/feedback")
def feedback(request: FeedbackRequest) -> dict[str, str]:
    try:
        record_feedback(request.task_id, request.rating, request.correction)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return {"status": "recorded"}


@app.post("/api/improve/propose")
def improvement() -> dict[str, Any]:
    return propose_improvement()

