"""
AI Layer API
Run:   python -m uvicorn api:app --reload
Open:  http://127.0.0.1:8000        (the prototype)
Docs:  http://127.0.0.1:8000/docs   (test the endpoints)

Set GROQ_API_KEY and LLM_MODEL in this same terminal first.
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from agentTrial import chat, match

app = FastAPI(title="Smart Business Collaboration Agent - AI Layer")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
HERE = Path(__file__).parent


class ChatIn(BaseModel):
    session_id: str
    message: str


@app.get("/", response_class=HTMLResponse)
def home():
    page = HERE / "prototype.html"
    if page.exists():
        return page.read_text(encoding="utf-8")
    return "<h3>AI layer is running. Put prototype.html next to api.py to see the UI.</h3>"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat")
def chat_endpoint(body: ChatIn):
    """MAIN endpoint. The user's message (any language) goes in; the agent's reply,
    understood profile, activity trace and ranked partners come out.
    Use the same session_id for the whole conversation."""
    return chat(body.session_id, body.message)


@app.post("/match")
def match_endpoint(company: dict):
    """Structured version: send a ready company profile instead of free text."""
    return match(company)