"""
Smart Business Collaboration Agent  (AI layer)
==============================================
What it does:
  1. INTAKE     - turns the user's free-text description into a company profile
  2. AGENT LOOP - plans -> searches -> scores -> self-checks -> submits ranked partners
  3. FOLLOW-UP  - the user can ask "why?" or say "only Cairo" and the agent answers / re-runs

Setup (PowerShell):
    pip install openai
    $env:GROQ_API_KEY="your-key"
    $env:LLM_MODEL="openai/gpt-oss-120b"
Keep companies.csv in the same folder.
"""
import csv
import json
import os
import re
import time
from pathlib import Path

from openai import OpenAI, RateLimitError

MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
client = OpenAI(
    base_url=os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1"),
    api_key=os.getenv("LLM_API_KEY") or os.getenv("GROQ_API_KEY") or "not-set",
)


def llm_call(**kwargs):
    """Call the LLM; wait and retry if the free tier says 'too many requests'."""
    for attempt in range(4):
        try:
            return client.chat.completions.create(model=MODEL, **kwargs)
        except RateLimitError:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))


# ---------------------------------------------------------------
# 1. DATA + SCORING (plain Python - no AI, fully explainable)
# ---------------------------------------------------------------
def tokens(text):
    return {t.strip().lower() for t in (text or "").split(";") if t.strip()}


def load_companies(path=None):
    path = path or Path(__file__).parent / "companies.csv"
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


COMPANIES = load_companies()
BY_ID = {c["id"]: c for c in COMPANIES}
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
    a, b = tokens(a), tokens(b)
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def score_pair(me, other):
    industry = 35 if other["industry"] in COMPLEMENTARY.get(me.get("industry", ""), set()) else 0
    audience = 25 * overlap(me.get("target_audience"), other["target_audience"])
    city = 15 if me.get("city", "").lower() == other["city"].lower() and me.get("city") else 0
    need = (overlap(me.get("looking_for"), other["offers"]) +
            overlap(other["looking_for"], me.get("offers"))) / 2
    size = 10 if me.get("size") == other["size"] else 0
    breakdown = {"industry_fit": round(industry, 1), "audience_overlap": round(audience, 1),
                 "same_city": city, "mutual_needs": round(15 * need, 1), "similar_size": size}
    return round(sum(breakdown.values()), 1), breakdown


def ranked_candidates(me, industries=None, limit=None):
    rows = []
    for c in COMPANIES:
        if industries and c["industry"] not in industries:
            continue
        s, b = score_pair(me, c)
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
                        max_tokens=max_tokens, temperature=0.2)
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
# ---------------------------------------------------------------
TOOLS = [
    {"name": "search_companies",
     "description": "Search the database for partners in the given industries. Returns the 6 "
                    "most relevant companies per industry (already ordered best-first).",
     "input_schema": {"type": "object",
                      "properties": {"industries": {"type": "array", "items": {"type": "string"}}},
                      "required": ["industries"]}},
    {"name": "score_match",
     "description": "Compute the compatibility score (0-100) with a breakdown for one candidate.",
     "input_schema": {"type": "object", "properties": {"company_id": {"type": "string"}},
                      "required": ["company_id"]}},
    {"name": "get_company_details",
     "description": "Get the full profile of a candidate (use before writing outreach).",
     "input_schema": {"type": "object", "properties": {"company_id": {"type": "string"}},
                      "required": ["company_id"]}},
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
        wanted = {i.lower() for i in args.get("industries", [])}
        out = []
        for ind in wanted:   # best 6 per industry, ranked in code
            for _, _, c in ranked_candidates(me, industries={ind}, limit=6):
                out.append({"id": c["id"], "name": c["name"], "industry": c["industry"], "city": c["city"]})
        return out
    if name == "score_match":
        other = BY_ID.get(str(args.get("company_id")))
        if not other:
            return {"error": "unknown company_id"}
        total, bd = score_pair(me, other)
        return {"company_id": other["id"], "score": total, "breakdown": bd}
    if name == "get_company_details":
        c = BY_ID.get(str(args.get("company_id")))
        return {k: c[k] for k in ("id", "name", "industry", "description", "target_audience",
                                  "city", "size", "offers", "looking_for")} if c else {"error": "unknown company_id"}
    return {"error": f"unknown tool {name}"}


SYSTEM = f"""You are a business partnership agent. Find the best collaboration partners for a company.
Available industries: {INDUSTRIES}

Work in this order:
1. PLAN: decide which partner industries would help most.
2. SEARCH: call search_companies (one call may list several industries). You MUST cover EVERY item
   in the company's looking_for list with at least one relevant industry.
3. SCORE: call score_match for every promising candidate (at least 6).
4. SELF-CHECK: drop weak (score under 50) or irrelevant candidates. If fewer than 5 good ones
   remain, search other industries.
5. DETAILS: call get_company_details for your final 5 (request them together in one step).
6. SUBMIT: call submit_recommendations ONCE with exactly 5 recommendations (fewer only if
   fewer than 5 candidates are good). For each: a specific reason (max 2 sentences, real facts
   from both profiles), exactly 3 practical collaboration ideas, and a first outreach message
   (max 60 words).

Rules:
- Never use placeholders like [Name]. Address the message to the candidate company by its name
  and sign it with the user's company name.
- Never invent facts. Use only data returned by tools.
- Write plan_summary, reasons, ideas and messages in the same language as the user's original request.
- Follow any extra user instructions you are given."""


def run_agent(me, user_text="", extra="", max_steps=20):
    content = "Company profile:\n" + json.dumps(me, ensure_ascii=False)
    if user_text:
        content += "\n\nUser's original request:\n" + user_text
    if extra:
        content += "\n\nExtra instructions from the user (must follow):\n" + extra
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}]
    trace, result = [], None   # trace = what the agent did (shown in the UI)

    for _ in range(max_steps):
        resp = llm_call(messages=messages, tools=OPENAI_TOOLS, tool_choice="auto",
                        max_tokens=4000, temperature=0.3)
        msg = resp.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))
        if msg.content and msg.content.strip():
            trace.append({"type": "thought", "text": msg.content.strip()})
        if not msg.tool_calls:
            break
        for call in msg.tool_calls:
            name = call.function.name
            args = json.loads(call.function.arguments or "{}")
            trace.append({"type": "tool_call", "tool": name, "input": args})
            if name == "submit_recommendations":
                result, out = args, "Submitted."
            else:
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
    """Run the agent. Falls back to pure scoring if the LLM fails."""
    try:
        out = run_agent(me, user_text, extra)
        if out["result"]:
            result = finalize(me, out["result"])
            if result["recommendations"]:
                return {"status": "ok", "trace": out["trace"], "result": result}
    except Exception as e:
        print("Agent failed, using fallback:", e)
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
  (scores and breakdowns are out of: industry_fit 35, audience_overlap 25, same_city 15,
  mutual_needs 15, similar_size 10). Max 80 words.
- "refine": the user wants different results (a filter, an exclusion, other needs, a new goal,
  a different tone for messages). Put changed profile fields in "profile_updates"
  (allowed values: industry in {INDUSTRIES}; audience in {AUDIENCES}; offers/looking_for in {NEEDS};
  city in English) and a short English instruction for the search agent in "instructions"
  (for example: "exclude Nile Events; prefer partners that target students; write messages casually").
Write "answer" in the user's language."""


def chat(session_id, message):
    s = SESSIONS.setdefault(session_id, {"profile": None, "msgs": [], "result": None})
    s["msgs"].append({"role": "user", "content": message})
    try:
        out = _first_turn(s) if s["profile"] is None else _follow_up(s, message)
    except Exception as e:
        out = {"mode": "error", "reply": f"Sorry, something went wrong ({str(e)[:100]}). Please try again.",
               "profile": s["profile"], "status": "error", "trace": [], "result": None}
    s["msgs"].append({"role": "assistant", "content": out["reply"]})
    out["session_id"] = session_id
    return out


def _first_turn(s):
    user_text = "\n".join(m["content"] for m in s["msgs"] if m["role"] == "user")
    p = extract_profile(user_text)
    if p.get("question") and not p.get("industry"):
        return {"mode": "clarify", "reply": p["question"], "profile": None,
                "status": "ok", "trace": [], "result": None}
    profile = clean_profile(p)
    res = match(profile, user_text=user_text)
    s["profile"], s["result"] = profile, res["result"]
    return {"mode": "new", "reply": res["result"].get("plan_summary") or "Here are my top picks.",
            "profile": profile, "status": res["status"], "trace": res["trace"], "result": res["result"]}


def _follow_up(s, message):
    me = s["profile"]
    top = [{"id": c["id"], "name": c["name"], "industry": c["industry"], "city": c["city"],
            "score": sc, "breakdown": bd} for sc, bd, c in ranked_candidates(me, limit=12)]
    mentioned = [{"name": c["name"], "industry": c["industry"], "city": c["city"],
                  "offers": c["offers"], "looking_for": c["looking_for"],
                  "score": score_pair(me, c)[0], "breakdown": score_pair(me, c)[1]}
                 for c in COMPANIES if c["name"].lower() in message.lower()]
    ctx = {"profile": me,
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
