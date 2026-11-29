"""
DEMO API (the backend teammate's layer replaces this; it shows how to call the AI layer).
API for the React app.  Run:  uvicorn api:app --reload --port 8000
Docs (try every endpoint): http://localhost:8000/docs
Roles:  Scout = agent loop (agentTrial) | Analyst = scoring + decisions | Strategist = briefs
        Writer = messages | Critic = brief review.  One model, different prompts.
"""
import os
from typing import Dict, List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import agentTrial as core
import demo_store as store
import learning
from briefs import generate_brief
from csv_upload import parse_csv
from decisions import decisions, rerank
from writer import write_message

app = FastAPI(title="Smart Business Collaboration Agent")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
                   allow_methods=["*"], allow_headers=["*"])
store.boot()
STATES = {}   # demo: conversation state per session (your backend keeps this in its database)


def _profile(session_id, profile=None):
    p = (STATES.get(session_id or "") or {}).get("profile") or (core.clean_profile(profile) if profile else None)
    if not p:
        raise HTTPException(400, "Unknown session_id. Call /chat first, or send a 'profile'.")
    return p


def _partner(pid):
    if pid not in core.BY_ID:
        raise HTTPException(404, f"Unknown partner_id {pid}")


class ChatIn(BaseModel):
    session_id: str
    message: str
    goal: Optional[str] = None
    budget: Optional[str] = None
    city: Optional[str] = None


class BriefIn(BaseModel):
    session_id: Optional[str] = None
    partner_id: str
    profile: Optional[dict] = None
    weights: Optional[Dict[str, float]] = None
    language: str = "en"


class DecisionsIn(BaseModel):
    session_id: Optional[str] = None
    profile: Optional[dict] = None
    partner_ids: Optional[List[str]] = None
    weights: Optional[Dict[str, float]] = None
    language: str = "en"


class RerankIn(BaseModel):
    session_id: Optional[str] = None
    profile: Optional[dict] = None
    weights: Optional[Dict[str, float]] = None
    city: Optional[str] = None
    industry: Optional[str] = None
    min_score: float = 0
    limit: int = 5
    exclude_ids: List[str] = []


class MessageIn(BaseModel):
    session_id: Optional[str] = None
    profile: Optional[dict] = None
    partner_id: str
    channel: str = "email"
    language: Optional[str] = None
    tone: Optional[str] = None
    extra: str = ""


class PipelineIn(BaseModel):
    session_id: str
    partner_id: str
    stage: str = "not_contacted"
    note: Optional[str] = None


class FeedbackIn(BaseModel):
    session_id: str
    partner_id: str
    event: str = "dismiss"
    reason: str = ""


class SettingsIn(BaseModel):
    weights: Optional[Dict[str, float]] = None
    brand_voice: Optional[str] = None
    language: Optional[str] = None


@app.get("/health")
def health():
    return {"ok": True, "model": core.MODEL, "companies": len(core.COMPANIES),
            "llm_key_set": core.client.api_key not in ("", "not-set")}


@app.post("/chat")
def chat(body: ChatIn):
    state = STATES.setdefault(body.session_id, core.new_state())
    out = core.chat_state(state, body.message, hints={"goal": body.goal, "budget": body.budget, "city": body.city})
    return {**out, "session_id": body.session_id}


@app.post("/brief")
def brief(body: BriefIn):
    _partner(body.partner_id)
    return generate_brief(_profile(body.session_id, body.profile), body.partner_id, body.weights, body.language)


@app.post("/decisions")
def decisions_ep(body: DecisionsIn):
    return decisions(_profile(body.session_id, body.profile), body.partner_ids, body.weights, body.language)


@app.post("/rerank")
def rerank_ep(body: RerankIn):
    return rerank(_profile(body.session_id, body.profile), body.weights, body.city, body.industry,
                  body.min_score, body.limit, tuple(body.exclude_ids))


@app.post("/message")
def message(body: MessageIn):
    _partner(body.partner_id)
    st = store.settings()
    return write_message(_profile(body.session_id, body.profile), body.partner_id, body.channel,
                         body.language or st["language"], body.tone or st["brand_voice"], body.extra)


@app.get("/pipeline")
def get_pipeline(session_id: str):
    return store.get_pipeline(session_id)


@app.put("/pipeline")
def put_pipeline(body: PipelineIn):
    _partner(body.partner_id)
    try:
        item = store.upsert(body.session_id, _profile(body.session_id), body.partner_id, body.stage, body.note)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"item": item, **store.get_pipeline(body.session_id)}


@app.delete("/pipeline/{partner_id}")
def delete_pipeline(partner_id: str, session_id: str):
    store.remove(session_id, partner_id)
    return store.get_pipeline(session_id)


@app.post("/feedback")
def feedback(body: FeedbackIn):
    _partner(body.partner_id)
    if body.event == "dismiss":
        me = _profile(body.session_id)
        store.log_feedback(body.session_id, learning.feedback_row(me, core.BY_ID[body.partner_id], 0,
                                                                  "dismissed: " + body.reason[:80]))
    return {"ok": True}


@app.post("/learn")
def learn(simulate: bool = False, session_id: Optional[str] = None):
    """simulate=true adds DEMO outcomes first (labelled 'simulated'), then re-learns the weights."""
    if simulate and session_id:
        for row in learning.simulate_feedback_rows(_profile(session_id)):
            store.log_feedback(session_id, row)
    result = learning.learn_weights(store.feedback_rows(), core.get_weights())
    if result["updated"]:
        store.save_weights(result["weights"])
    return result


@app.get("/settings")
def get_settings():
    return {"weights": core.get_weights(), "defaults": core.DEFAULT_WEIGHTS, **store.settings()}


@app.put("/settings")
def put_settings(body: SettingsIn):
    store.save_settings(brand_voice=body.brand_voice if body.brand_voice in ("formal", "friendly", "casual") else None,
                        language=body.language if body.language in ("en", "ar") else None)
    if body.weights is not None:
        store.save_weights(body.weights)
    return get_settings()


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    raw = await file.read()
    if len(raw) > 5_000_000:
        raise HTTPException(413, "File too large (max 5 MB)")
    out = parse_csv(raw)
    saved = store.save_uploaded(out["accepted"]) if out["accepted"] else 0
    return {"imported": saved, "rejected": out["rejected"], "warnings": out["warnings"],
            "total_companies": len(core.COMPANIES)}


@app.delete("/upload")
def reset_upload():
    store.reset_uploads()
    return {"total_companies": len(core.COMPANIES)}
