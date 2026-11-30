"""
Smart Business Collaboration Agent  (AI layer)
==============================================
What it does:
  1. INTAKE     - turns the user's free-text description into a company profile
  2. AGENT LOOP - search (Python scoring) -> LLM writes the ranked recommendations
  3. FOLLOW-UP  - the user can ask "why?" or say "only Cairo" and the agent answers / re-runs

V4 changes: every API call goes through one lock + a rolling 60s token budget (llm_call);
  request id in every log line; goal/budget free text kept as goal_note/budget_note;
  search_companies returns the best 10 overall among the requested industries; compare_pools() quality check.

V3 changes (rate-limit friendly):
  - search_companies now returns scores + key fields, so the LLM does NOT call score/details tools one by one
  - agent run = 2 LLM calls (forced search -> forced submit) instead of 30+
  - clean message history (no 'reasoning' field sent back), reasoning_effort=low
  - retry waits exactly the time Groq asks for; no retry loop on 429 inside match()
  - one agent run at a time (semaphore) so parallel requests don't share the 8000 TPM

Setup (PowerShell):
    pip install openai
    $env:GROQ_API_KEY="your-key"
    $env:LLM_MODEL="openai/gpt-oss-120b"
Keep companies.csv in the same folder.
"""
import contextvars
import csv
import json
import os
import re
import threading
import time
import uuid
from pathlib import Path

from openai import APIConnectionError, APITimeoutError, OpenAI, RateLimitError

MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
client = OpenAI(
    base_url=os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1"),
    api_key=os.getenv("LLM_API_KEY") or os.getenv("GROQ_API_KEY") or "not-set",
    max_retries=0,
)

USAGE = {"calls": 0, "tokens": 0}   # printed at the end so you can see the cost of a run
AGENT_LOCK = threading.Semaphore(1)  # one agent run at a time (shared TPM limit)

# ---- request id in every log line: lets you see if the SAME request is sent twice ----
REQ_ID = contextvars.ContextVar("req_id", default="-")


def new_request_id():
    rid = uuid.uuid4().hex[:6]
    REQ_ID.set(rid)
    return rid


def log(msg):
    print(f"[{REQ_ID.get()}] {msg}", flush=True)


# ---- every API call goes through ONE lock + a rolling 60s token budget (per process) ----
LLM_LOCK = threading.Lock()
TPM_BUDGET = int(os.getenv("TPM_BUDGET", "7000"))   # a bit under the real limit (8000 on Groq free tier)
_WINDOW = []                                         # [(timestamp, tokens)] of calls in the last 60s


def _estimate_tokens(kwargs):
    """Rough size of a call: ~3 chars per token for messages + tools, plus room for the answer."""
    text = json.dumps(kwargs.get("messages", []), ensure_ascii=False, default=str)
    text += json.dumps(kwargs.get("tools", []), ensure_ascii=False, default=str)
    return len(text) // 3 + 1000


def _wait_for_budget(est):
    """Block until the last 60 seconds + this call fit inside TPM_BUDGET. Call while holding LLM_LOCK."""
    while True:
        now = time.time()
        _WINDOW[:] = [(t, n) for t, n in _WINDOW if now - t < 60]
        if not _WINDOW or sum(n for _, n in _WINDOW) + est <= TPM_BUDGET:
            return
        wait = max(_WINDOW[0][0] + 60 - now, 0.5)
        log(f"[LLM] waiting {wait:.1f}s for token budget")
        time.sleep(wait)


def _retry_after(msg, default):
    """Read 'Please try again in 13.785s' / '652.5ms' from the error and wait that long."""
    m = re.search(r"try again in ([\d.]+)\s*(ms|s)", msg)
    if not m:
        return default
    v = float(m.group(1))
    return (v / 1000 if m.group(2) == "ms" else v) + 0.5


def llm_call(**kwargs):
    """Call the LLM and print one progress line per call. Retries on 429 (not when the DAILY token
    limit is used up) and on timeouts / network errors."""
    for attempt in range(4):
        try:
            with LLM_LOCK:                      # one API call at a time, inside the token budget
                _wait_for_budget(_estimate_tokens(kwargs))
                t0 = time.time()
                resp = client.chat.completions.create(model=MODEL, **kwargs)
                u = getattr(resp, "usage", None)
                used = getattr(u, "total_tokens", 0) or 0
                _WINDOW.append((time.time(), used))
                USAGE["calls"] += 1
                USAGE["tokens"] += used
            log(f"[LLM] call {USAGE['calls']}: {time.time() - t0:.1f}s, {used} tokens "
                f"(total so far {USAGE['tokens']})")
            return resp
        except RateLimitError as e:             # the sleep below happens OUTSIDE the lock
            msg = str(e)
            log(f"[LLM] RATE LIMIT (attempt {attempt + 1}/4): {msg[:300]}")
            if attempt == 3 or "(TPD)" in msg or "per day" in msg.lower():
                raise
            time.sleep(_retry_after(msg, 15 * (attempt + 1)))
        except (APITimeoutError, APIConnectionError) as e:
            log(f"[LLM] timeout / network problem (attempt {attempt + 1}/4): {repr(e)[:150]}")
            if attempt == 3:
                raise
            time.sleep(3)


# ---------------------------------------------------------------
# 1. DATA + SCORING (plain Python - no AI, fully explainable)
# ---------------------------------------------------------------
def tokens(text):
    return {t.strip().lower() for t in (text or "").split(";") if t.strip()}


FIELDS = ["id", "name", "industry", "description", "target_audience", "city", "size",
          "offers", "looking_for", "email", "phone", "website", "source"]


def find_companies_csv():
    """Where is companies.csv? Order: env COMPANIES_CSV, then next to this file, then the usual nearby folders."""
    here = Path(__file__).resolve().parent
    env = os.getenv("COMPANIES_CSV")
    candidates = ([Path(env)] if env else []) + [
        here / "companies.csv", here / "data" / "companies.csv",
        here.parent / "companies.csv", here.parent / "data" / "companies.csv",
        here.parent.parent / "data" / "companies.csv",
    ]
    for c in candidates:
        if c.is_file():
            return c
    raise FileNotFoundError("companies.csv not found. Looked in:\n  " + "\n  ".join(str(c) for c in candidates)
                            + "\nPut it in one of these places or set $env:COMPANIES_CSV=\"full\\path\\companies.csv\"")


def load_companies(path=None):
    path = path or find_companies_csv()
    with open(path, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r.setdefault("source", "sample")
        for k in ("email", "phone", "website"):
            r[k] = (r.get(k) or "").strip()
    return rows


def contact_of(c):
    """Contact details exactly as stored. None = 'Not in our data'. Never shown to the LLM."""
    return {k: (c.get(k) or "").strip() or None for k in ("email", "phone", "website")}


COMPANIES = load_companies()      # default data source; replace it with set_companies(rows_from_db)
BY_ID = {c["id"]: c for c in COMPANIES}


def set_companies(rows):
    """Backend hook: give the AI layer the companies (list of dicts with the FIELDS keys, from your
    database). Updates the shared lists IN PLACE. Call at startup and again after any upload."""
    COMPANIES[:] = [{**{k: "" for k in FIELDS}, **r} for r in rows]
    BY_ID.clear()
    BY_ID.update({c["id"]: c for c in COMPANIES})
    return len(COMPANIES)


INDUSTRIES = sorted({c["industry"] for c in COMPANIES})
AUDIENCES = sorted({t for c in COMPANIES for t in tokens(c["target_audience"])})
NEEDS = sorted({t for c in COMPANIES for col in ("offers", "looking_for") for t in tokens(c[col])})

_PAIRS = {
    "fashion": ["events", "digital_marketing", "photography", "logistics",
                "influencer_marketing", "printing", "fitness"],
    "food_beverage": ["events", "digital_marketing", "logistics", "photography",
                      "coworking", "fitness", "influencer_marketing"],
    "fitness": ["events", "digital_marketing", "influencer_marketing"],
    "events": ["photography", "printing", "influencer_marketing", "digital_marketing"],
    "coworking": ["events", "digital_marketing", "printing"],
}
COMPLEMENTARY = {}
for a, others in _PAIRS.items():
    for b in others:
        COMPLEMENTARY.setdefault(a, set()).add(b)
        COMPLEMENTARY.setdefault(b, set()).add(a)


def overlap(a, b):
    """Exact keyword overlap (the v1 method, kept as an evaluation baseline)."""
    a, b = tokens(a), tokens(b)
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


# ---- scoring weights are a PARAMETER (Settings sliders, Decide what-if, learning loop) ----
DEFAULT_WEIGHTS = {"industry_fit": 35, "audience_overlap": 25, "same_city": 15,
                   "mutual_needs": 15, "similar_size": 10}
CRITERIA = list(DEFAULT_WEIGHTS)


def normalize_weights(w=None):
    """Any non-negative numbers -> weights that always add up to 100."""
    out = {}
    for k, d in DEFAULT_WEIGHTS.items():
        try:
            v = float((w or {}).get(k, d))
        except (TypeError, ValueError):
            v = float(d)
        out[k] = max(v, 0.0)
    total = sum(out.values())
    if total <= 0:
        return dict(DEFAULT_WEIGHTS)
    return {k: round(v * 100 / total, 2) for k, v in out.items()}


CURRENT_WEIGHTS = dict(DEFAULT_WEIGHTS)   # per-process default; the backend owns persistence


def get_weights():
    return dict(CURRENT_WEIGHTS)


def set_weights(w):
    """Set the default weights used when a function is called without weights=. Returns normalised weights.
    (Save them yourself in the database; nothing is written to disk here.)"""
    global CURRENT_WEIGHTS
    CURRENT_WEIGHTS = normalize_weights(w)
    return get_weights()


# ---- "mutual needs": synonym groups + shared word pieces (fixes weak keyword-only scores) ----
# EDIT THESE to match the vocabulary in your companies.csv  (print it with: python -c
# "import agentTrial as a; print(a.NEEDS)"). Tokens that are not listed are simply ignored.
SYNONYM_GROUPS = [
    {"photography", "photo_shoots", "video", "video_production", "content_creation", "lookbook", "reels"},
    {"social_media", "digital_marketing", "online_ads", "advertising", "marketing", "ads",
     "influencer_marketing", "influencer_reach", "influencers", "brand_visibility", "branding",
     "campaign_reach"},
    {"venue", "venues", "event_space", "space", "coworking_space", "pop_up"},
    {"printing", "merchandise", "merch", "branded_merchandise", "packaging"},
    {"delivery", "logistics", "shipping", "distribution", "same_day_delivery", "warehousing"},
    {"sponsorship", "sponsors", "funding", "brand_partnerships"},
    {"events", "event_planning", "event_organizing", "activations", "community", "student_reach"},
    {"catering", "food", "beverages", "food_supply"},
    {"training", "coaching", "workshops", "fitness_classes"},
]
_SYN = {}
for _i, _g in enumerate(SYNONYM_GROUPS):
    for _t in _g:
        _SYN.setdefault(_t, set()).add(_i)


def need_similarity(a, b):
    """1.0 identical, 0.7 same synonym group, 0.5 share a word piece, else 0."""
    if a == b:
        return 1.0
    if _SYN.get(a, set()) & _SYN.get(b, set()):
        return 0.7
    pa = {w for w in a.split("_") if len(w) > 3}
    pb = {w for w in b.split("_") if len(w) > 3}
    return 0.5 if pa & pb else 0.0


def soft_overlap(a, b):
    a, b = tokens(a), tokens(b)
    if not a or not b:
        return 0.0
    small, large = (a, b) if len(a) <= len(b) else (b, a)
    return sum(max(need_similarity(x, y) for y in large) for x in small) / len(small)


def fractions(me, other, synonyms=True):
    """Raw 0..1 value of each criterion (no weights). Used by scoring, decisions, learning."""
    fn = soft_overlap if synonyms else overlap
    my_city = (me.get("city") or "").lower()
    return {
        "industry_fit": 1.0 if other["industry"] in COMPLEMENTARY.get(me.get("industry", ""), set()) else 0.0,
        "audience_overlap": overlap(me.get("target_audience"), other["target_audience"]),
        "same_city": 1.0 if my_city and my_city == other["city"].lower() else 0.0,
        "mutual_needs": (fn(me.get("looking_for"), other["offers"]) +
                         fn(other["looking_for"], me.get("offers"))) / 2,
        "similar_size": 1.0 if me.get("size") == other["size"] else 0.0,
    }


def score_pair(me, other, weights=None, synonyms=True):
    """Returns (total 0-100, breakdown). weights=None uses the saved Settings weights."""
    w = CURRENT_WEIGHTS if weights is None else normalize_weights(weights)
    fr = fractions(me, other, synonyms)
    breakdown = {k: round(fr[k] * w[k], 1) for k in CRITERIA}
    return round(sum(breakdown.values()), 1), breakdown


def ranked_candidates(me, industries=None, limit=None, weights=None, synonyms=True):
    rows = []
    for c in COMPANIES:
        if industries and c["industry"] not in industries:
            continue
        s, b = score_pair(me, c, weights, synonyms)
        rows.append((s, b, c))
    rows.sort(key=lambda x: x[0], reverse=True)
    return rows[:limit] if limit else rows


# ---------------------------------------------------------------
# 2. PROFILE CLEANING (code enforces the vocabulary, not the LLM)
# ---------------------------------------------------------------
def _norm_tokens(v):
    if isinstance(v, list):
        v = ";".join(str(x) for x in v)
    v = str(v or "").replace(",", ";")
    return [t.strip().lower().replace(" ", "_") for t in v.split(";") if t.strip()]


def clean_profile(p, base=None):
    out = dict(base or {})
    for k in ("name", "industry", "description", "city", "size"):
        if p.get(k):
            out[k] = str(p[k]).strip()
    for k, vocab in (("target_audience", AUDIENCES), ("offers", NEEDS), ("looking_for", NEEDS)):
        if p.get(k) is not None:
            out[k] = ";".join(t for t in _norm_tokens(p[k]) if t in vocab)
    for k, allowed in (("goal", {"reach", "sales", "events", "credibility"}),
                       ("budget", {"low", "medium", "high"})):
        v = str(p.get(k) or "").strip()
        if not v:
            continue
        if v.lower() in allowed:
            out[k] = v.lower()
        else:                       # free text ("10000 EGP", "find marketing partners") is kept for the agent
            out[k + "_note"] = v[:200]
    if str(out.get("size", "")).lower() not in {"small", "medium", "large"}:
        out["size"] = "small"
    else:
        out["size"] = out["size"].lower()
    for k, d in {"name": "Your business", "industry": "", "description": "", "city": "",
                 "target_audience": "", "offers": "", "looking_for": ""}.items():
        out.setdefault(k, d)
    return out


def llm_json(system, user, max_tokens=1500):
    for _ in range(2):
        resp = llm_call(messages=[{"role": "system", "content": system},
                                  {"role": "user", "content": user}],
                        max_tokens=max_tokens, temperature=0.2,
                        extra_body={"reasoning_effort": "low"})
        m = re.search(r"\{.*\}", resp.choices[0].message.content or "", re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
    raise ValueError("The model did not return valid JSON")


EXTRACT_SYSTEM = f"""You convert a business owner's free-text description (any language) into a JSON profile.
Return ONLY one JSON object with these keys:
name, industry, description, target_audience, city, size, offers, looking_for, question

- industry: the closest of {INDUSTRIES}. If none fits, use the user's own word.
- target_audience: ';'-separated, ONLY from {AUDIENCES}
- offers: ';'-separated, ONLY from {NEEDS} (what the business can give partners)
- looking_for: ';'-separated, ONLY from {NEEDS} (what the business wants from partners)
- city: English city name, or "" if not mentioned
- size: small, medium or large (small if unknown)
- name: the business name, or "Your business"
- description: one short English sentence
- question: null normally. ONLY if you truly cannot tell what the business does, a short
  clarifying question written in the user's language.
"""


def extract_profile(text):
    return llm_json(EXTRACT_SYSTEM, text)


# ---------------------------------------------------------------
# 3. TOOLS the agent can use
#    Only 2 tools now: search (Python does the scoring) and submit.
#    The search result already contains the score + key fields, so the LLM never has to
#    call score/details one company at a time.
# ---------------------------------------------------------------
TOOLS = [
    {"name": "search_companies",
     "description": "Search the database for partners in the given industries. Returns the best "
                    "candidates (max 10) already scored by code (0-100) and ordered best-first, with "
                    "their key details.",
     "input_schema": {"type": "object",
                      "properties": {"industries": {"type": "array", "items": {"type": "string"}}},
                      "required": ["industries"]}},
    {"name": "submit_recommendations",
     "description": "FINAL STEP. Submit the ranked recommendations. Call once.",
     "input_schema": {"type": "object", "properties": {
         "plan_summary": {"type": "string", "description": "1-2 sentences: partner types targeted and why"},
         "recommendations": {"type": "array", "items": {"type": "object", "properties": {
             "company_id": {"type": "string"}, "rank": {"type": "integer"}, "score": {"type": "number"},
             "reason": {"type": "string"},
             "collaboration_ideas": {"type": "array", "items": {"type": "string"}},
             "first_message": {"type": "string"}},
             "required": ["company_id", "rank", "reason", "collaboration_ideas", "first_message"]}},
         "rejected": {"type": "array", "items": {"type": "string"}}},
         "required": ["plan_summary", "recommendations"]}},
]
OPENAI_TOOLS = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                  "parameters": t["input_schema"]}} for t in TOOLS]


def execute_tool(name, args, me):
    if name == "search_companies":
        wanted = {str(i).lower() for i in args.get("industries", [])}
        # best 10 overall among the requested industries (no per-industry cap), case-insensitive
        pool = [(s, c) for s, _, c in ranked_candidates(me) if c["industry"].lower() in wanted]
        # LLM may pass an industry that doesn't exist -> fall back to the best overall
        if not pool:
            pool = [(s, c) for s, _, c in ranked_candidates(me, limit=10)]
        return [{"id": c["id"], "name": c["name"], "industry": c["industry"], "city": c["city"],
                 "score": s, "offers": c["offers"], "looking_for": c["looking_for"],
                 "description": (c["description"] or "")[:120]}
                for s, c in pool[:10]]
    return {"error": f"unknown tool {name}"}


SYSTEM = f"""You are a business partnership agent. Find the best collaboration partners for a company.
Available industries: {INDUSTRIES}

Workflow:
1. SEARCH: call search_companies once with all relevant partner industries. The results already
   include a compatibility score computed by code, plus each company's key details.
2. SUBMIT: call submit_recommendations once with the best 5 candidates (prefer higher scores,
   but skip a candidate if it is clearly irrelevant to the user's request).

Rules:
- Never invent company facts; use only the data returned by search_companies.
- Each recommendation must include a specific reason, exactly 3 practical collaboration ideas,
  and a first outreach message of at most 60 words.
- Never use placeholders like [Name]. Address the candidate by company name and sign with the user's company name.
- Use the same language as the user's original request.
- Follow extra user instructions.
"""


def _clean(msg):
    """Keep only what the API needs. msg.model_dump() also carries the model's 'reasoning', which
    would be re-sent (and re-billed) on every call."""
    d = {"role": "assistant", "content": msg.content or ""}
    if msg.tool_calls:
        d["tool_calls"] = [{"id": c.id, "type": "function",
                            "function": {"name": c.function.name, "arguments": c.function.arguments}}
                           for c in msg.tool_calls]
    return d


def _force(name):
    return {"type": "function", "function": {"name": name}}


def run_agent(me, user_text="", extra="", max_steps=4):
    content = "Company profile:\n" + json.dumps(me, ensure_ascii=False)
    if user_text:
        content += "\n\nUser's original request:\n" + user_text
    if extra:
        content += "\n\nExtra instructions from the user (must follow):\n" + extra
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}]
    trace, result = [], None   # trace = what the agent did (shown in the UI)
    searched = False

    for step in range(max_steps):
        # step 1 -> must search, afterwards -> must submit (2 LLM calls per run)
        choice = _force("submit_recommendations") if searched else _force("search_companies")
        resp = llm_call(messages=messages, tools=OPENAI_TOOLS, tool_choice=choice,
                        max_tokens=3000, temperature=0.3,
                        extra_body={"reasoning_effort": "low"})
        msg = resp.choices[0].message
        tool_names = [call.function.name for call in (msg.tool_calls or [])]
        log(f"[AGENT] Step {step + 1}: {tool_names or 'No tools'}")
        messages.append(_clean(msg))
        if msg.content and msg.content.strip():
            trace.append({"type": "thought", "text": msg.content.strip()})
        if not msg.tool_calls:
            break
        for call in msg.tool_calls:
            name = call.function.name
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            trace.append({"type": "tool_call", "tool": name, "input": args})
            if name == "submit_recommendations":
                result, out = args, "Submitted."
            else:
                searched = True
                out = json.dumps(execute_tool(name, args, me), ensure_ascii=False)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": out})
        if result:
            break
    return {"trace": trace, "result": result}


# ---------------------------------------------------------------
# 4. POST-PROCESSING + FALLBACK
# ---------------------------------------------------------------
def finalize(me, result):
    """Trust Python for scores/names; drop any company id the LLM made up."""
    recs, seen = [], set()
    for r in result.get("recommendations", []):
        other = BY_ID.get(str(r.get("company_id")))
        if not other or other["id"] in seen:
            continue
        seen.add(other["id"])
        total, bd = score_pair(me, other)
        r.update(company_id=other["id"], name=other["name"], industry=other["industry"],
                 city=other["city"], score=total, breakdown=bd)
        recs.append(r)
    recs.sort(key=lambda x: int(x.get("rank") or 99))
    for i, r in enumerate(recs, 1):
        r["rank"] = i
    result["recommendations"] = recs
    return result


def fallback_result(me, top_n=5):
    recs = []
    for i, (s, b, c) in enumerate(ranked_candidates(me, limit=top_n), 1):
        recs.append({"rank": i, "company_id": c["id"], "name": c["name"], "industry": c["industry"],
                     "city": c["city"], "score": s, "breakdown": b, "reason": "",
                     "collaboration_ideas": [], "first_message": ""})
    return {"plan_summary": "The AI explanation service is unavailable, so these are ranked by "
                            "compatibility score only.", "recommendations": recs, "rejected": []}


def match(me, user_text="", extra=""):
    """Run the agent once (one run at a time). Falls back to pure scoring if the LLM fails
    or the rate limit is hit - a second attempt would only burn more tokens."""
    with AGENT_LOCK:
        try:
            out = run_agent(me, user_text, extra)
            if out["result"]:
                result = finalize(me, out["result"])
                if result["recommendations"]:
                    return {"status": "ok", "trace": out["trace"], "result": result}
            log(f"Agent: no usable result. Last trace items: {out['trace'][-3:]}")
        except RateLimitError:
            log("Agent: rate limit, using fallback.")
        except Exception as e:
            log(f"Agent failed: {repr(e)[:300]}")
    return {"status": "fallback", "trace": [], "result": fallback_result(me)}


# ---------------------------------------------------------------
# 5. CONVERSATION (what the end user actually talks to)
# ---------------------------------------------------------------
SESSIONS = {}

ROUTER_SYSTEM = f"""You are the partnership agent, continuing a conversation with a business owner.
You receive: their profile, your current recommendations, scored candidates, and their new message.
Decide ONE action and return ONLY a JSON object:
{{"action": "answer" | "refine", "answer": "...", "profile_updates": {{}}, "instructions": "..."}}

- "answer": the user asks a question (why a company ranks where it does, why one is missing,
  compare two, explain a score). Put the reply in "answer" using ONLY the data provided
  (each breakdown value is out of its maximum, given in score_maxima). Max 80 words.
- "refine": the user wants different results (a filter, an exclusion, other needs, a new goal,
  a different tone for messages). Put changed profile fields in "profile_updates"
  (allowed values: industry in {INDUSTRIES}; audience in {AUDIENCES}; offers/looking_for in {NEEDS};
  city in English) and a short English instruction for the search agent in "instructions"
  (for example: "exclude Nile Events; prefer partners that target students; write messages casually").
Write "answer" in the user's language.
    - If several candidates have the same score, say they are tied and the order between them is not meaningful.
   Never invent reasons that are not in the data provided (for example alphabetical order)."""


def new_state():
    """Empty conversation state. The backend stores this dict (it is JSON-serialisable) per user."""
    return {"profile": None, "msgs": [], "result": None, "hints": {}}


def chat_state(state, message, hints=None):
    """One chat turn. `state` comes from your database (or new_state()) and is updated IN PLACE;
    save it again after the call. hints (optional): {'goal','budget','city'} from the Onboard form."""
    s = state
    if REQ_ID.get() == "-":          # the backend can call new_request_id() itself at the endpoint start
        new_request_id()
    log(f"[CHAT] new message: {message[:80]!r}")
    if hints:
        s["hints"] = {k: v for k, v in hints.items() if v}
    s["msgs"].append({"role": "user", "content": message})
    try:
        out = _first_turn(s) if s["profile"] is None else _follow_up(s, message)
    except Exception as e:
        out = {"mode": "error", "reply": f"Sorry, something went wrong ({str(e)[:100]}). Please try again.",
               "profile": s["profile"], "status": "error", "trace": [], "result": None}
    s["msgs"].append({"role": "assistant", "content": out["reply"]})
    return out


def chat(session_id, message, hints=None):
    """Convenience wrapper that keeps the state in memory (demo / agentTrial.py test only)."""
    out = chat_state(SESSIONS.setdefault(session_id, new_state()), message, hints)
    out["session_id"] = session_id
    return out


def _first_turn(s):
    user_text = "\n".join(m["content"] for m in s["msgs"] if m["role"] == "user")
    p = extract_profile(user_text)
    if p.get("question") and not p.get("industry"):
        return {"mode": "clarify", "reply": p["question"], "profile": None,
                "status": "ok", "trace": [], "result": None}
    profile = clean_profile({**p, **s.get("hints", {})})
    res = match(profile, user_text=user_text)
    s["profile"], s["result"] = profile, res["result"]
    return {"mode": "new", "reply": res["result"].get("plan_summary") or "Here are my top picks.",
            "profile": profile, "status": res["status"], "trace": res["trace"], "result": res["result"]}


def _follow_up(s, message):
    me = s["profile"]
    top = [{"id": c["id"], "name": c["name"], "industry": c["industry"], "city": c["city"],
            "score": sc, "breakdown": bd} for sc, bd, c in ranked_candidates(me, limit=12)]
    mentioned = []
    for c in COMPANIES:
        if c["name"].lower() in message.lower():
            sc, bd = score_pair(me, c)   # computed once per company
            mentioned.append({"name": c["name"], "industry": c["industry"], "city": c["city"],
                              "offers": c["offers"], "looking_for": c["looking_for"],
                              "score": sc, "breakdown": bd})
    ctx = {"profile": me, "score_maxima": get_weights(),
           "current_recommendations": [{"rank": r["rank"], "name": r["name"], "score": r["score"]}
                                       for r in (s["result"] or {}).get("recommendations", [])],
           "rejected_by_agent": (s["result"] or {}).get("rejected", []),
           "top_scored_candidates": top, "companies_mentioned_by_user": mentioned,
           "recent_conversation": s["msgs"][-7:-1]}
    d = llm_json(ROUTER_SYSTEM, json.dumps(ctx, ensure_ascii=False) + "\n\nUser message: " + message)

    if d.get("action") == "refine":
        profile = clean_profile(d.get("profile_updates") or {}, base=me)
        user_text = "\n".join(m["content"] for m in s["msgs"] if m["role"] == "user")
        res = match(profile, user_text=user_text, extra=d.get("instructions", ""))
        s["profile"], s["result"] = profile, res["result"]
        return {"mode": "refined", "reply": res["result"].get("plan_summary") or "I updated the results.",
                "profile": profile, "status": res["status"], "trace": res["trace"], "result": res["result"]}
    return {"mode": "answer", "reply": d.get("answer") or "Could you rephrase that?",
            "profile": me, "status": "ok", "trace": [], "result": None}


# ---------------------------------------------------------------
# 5b. QUALITY CHECK: does the industry filter lose good candidates?
#     python -c "import agentTrial as a; print(a.compare_pools({'industry':'fashion','city':'Cairo','size':'small','target_audience':'gen_z','offers':'','looking_for':'photography'}, ['events','fitness']))"
# ---------------------------------------------------------------
def compare_pools(me, industries, n=10):
    """Top-n over the whole database vs top-n inside the chosen industries."""
    me = clean_profile(me)
    wanted = {i.lower() for i in industries}
    overall = ranked_candidates(me, limit=n)
    filtered = [r for r in ranked_candidates(me) if r[2]["industry"].lower() in wanted][:n]
    a, b = {r[2]["id"] for r in overall}, {r[2]["id"] for r in filtered}
    return {"overlap": f"{len(a & b)} of {n}",
            "missed_by_filter": [(r[2]["name"], r[2]["industry"], r[0]) for r in overall if r[2]["id"] not in b]}



# ---------------------------------------------------------------
# 6. QUICK TEST:  python agentTrial.py
# ---------------------------------------------------------------
if __name__ == "__main__":
    out = chat("test", "I run a small streetwear brand in Cairo launching a summer collection. "
                       "I want to reach Gen Z on a small budget.")
    print("Profile:", json.dumps(out["profile"], ensure_ascii=False))
    print("Status:", out["status"], "| Mode:", out["mode"])
    print(out["reply"])
    for r in (out["result"] or {}).get("recommendations", []):
        print(f"  #{r['rank']} {r['name']} - {r['score']}")
    out = chat("test", "Why is the first one ranked first?")
    print("\nFollow-up:", out["reply"])
    print("LLM usage this run:", USAGE)