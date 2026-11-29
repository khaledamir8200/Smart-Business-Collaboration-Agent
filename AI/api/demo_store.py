"""
DEMO STORAGE (NOT part of the AI layer). JSON files in ./data that stand in for the backend teammate's
database: uploaded companies, pipeline board, outcome log, saved weights and settings.
The backend teammate replaces this file with real tables; api.py shows how the pieces connect.
"""
import csv
import json
import time
from pathlib import Path

import agentTrial as core
import learning
from agentTrial import BY_ID

DATA_DIR = Path(__file__).parent / "data"
UPLOAD_PATH, PIPE_PATH, FB_PATH = (DATA_DIR / "uploaded_companies.csv", DATA_DIR / "pipeline.json",
                                   DATA_DIR / "feedback.json")
WEIGHTS_PATH, SETTINGS_PATH = DATA_DIR / "weights.json", DATA_DIR / "settings.json"
STAGES = ["not_contacted", "contacted", "replied", "meeting", "active", "closed"]


def _load(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


def _save(path, obj):
    DATA_DIR.mkdir(exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1))


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


# ---- startup: companies + weights ----
def boot():
    """Load uploaded companies and saved weights into the AI layer."""
    rows = list(core.COMPANIES)
    if UPLOAD_PATH.exists():
        rows += core.load_companies(UPLOAD_PATH)
    core.set_companies(rows)
    core.set_weights(_load(WEIGHTS_PATH, core.DEFAULT_WEIGHTS))


def save_weights(w):
    _save(WEIGHTS_PATH, core.set_weights(w))
    return core.get_weights()


def settings():
    return {"brand_voice": "friendly", "language": "en", **_load(SETTINGS_PATH, {})}


def save_settings(**kw):
    st = {**settings(), **{k: v for k, v in kw.items() if v}}
    _save(SETTINGS_PATH, st)
    return st


# ---- uploads ----
def save_uploaded(rows):
    DATA_DIR.mkdir(exist_ok=True)
    new = not UPLOAD_PATH.exists()
    with open(UPLOAD_PATH, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=core.FIELDS, extrasaction="ignore")
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({**r, "source": "upload"})
    core.set_companies(list(core.COMPANIES) + [{**r, "source": "upload"} for r in rows])
    return len(rows)


def reset_uploads():
    UPLOAD_PATH.unlink(missing_ok=True)
    core.set_companies([c for c in core.COMPANIES if c.get("source") != "upload"])


# ---- pipeline + outcome log ----
def log_feedback(user, row):
    fb = _load(FB_PATH, [])
    fb.append({**row, "user": user, "at": _now()})
    _save(FB_PATH, fb)


def feedback_rows(user=None):
    return [f for f in _load(FB_PATH, []) if user is None or f["user"] == user]


def upsert(user, me, partner_id, stage="not_contacted", note=None):
    if partner_id not in BY_ID or stage not in STAGES:
        raise ValueError("unknown partner_id or stage")
    pipe = _load(PIPE_PATH, {})
    items = pipe.setdefault(user, {})
    it = items.get(partner_id) or {"partner_id": partner_id, "name": BY_ID[partner_id]["name"], "stage": None,
                                   "notes": [], "history": [], "added_at": _now(),
                                   "score": core.score_pair(me, BY_ID[partner_id])[0]}
    if stage != it["stage"]:
        it["stage"] = stage
        it["history"].append({"stage": stage, "at": _now()})
        reached = {h["stage"] for h in it["history"]}
        if stage in learning.POSITIVE_STAGES:
            log_feedback(user, learning.feedback_row(me, BY_ID[partner_id], 1, f"stage:{stage}"))
        elif stage == "closed" and not (reached & learning.POSITIVE_STAGES):
            log_feedback(user, learning.feedback_row(me, BY_ID[partner_id], 0, "closed without reply"))
    if note:
        it["notes"].append({"text": note, "at": _now()})
    it["updated_at"] = _now()
    items[partner_id] = it
    _save(PIPE_PATH, pipe)
    return it


def remove(user, partner_id):
    pipe = _load(PIPE_PATH, {})
    pipe.get(user, {}).pop(partner_id, None)
    _save(PIPE_PATH, pipe)


def get_pipeline(user):
    items = list(_load(PIPE_PATH, {}).get(user, {}).values())
    counts = {s: sum(1 for i in items if i["stage"] == s) for s in STAGES}
    contacted = len(items) - counts["not_contacted"]
    replied = sum(1 for i in items if {h["stage"] for h in i["history"]} & learning.POSITIVE_STAGES)
    return {"stages": STAGES, "items": items, "counts": counts,
            "summary": {"tracked": len(items), "contacted": contacted, "replies": replied,
                        "meetings": counts["meeting"] + counts["active"]},
            "kpis": {"outreach_sent": {"done": contacted, "target": len(items)},
                     "replies": {"done": replied, "target": contacted}}}
