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

def _search_constraints(user_text="", me=None, extra=""):
    me = me or {}
    text = "\n".join(x for x in (user_text or "", extra or "") if x).casefold()
    available_cities = {str(c.get("city", "")).strip().casefold() for c in COMPANIES if c.get("city")}

    city_aliases = {
        "alexandria": (
            "alexandria",
            "\u0627\u0644\u0625\u0633\u0643\u0646\u062f\u0631\u064a\u0629",
            "\u0627\u0633\u0643\u0646\u062f\u0631\u064a\u0629",
        ),
        "assiut": (
            "assiut",
            "asyut",
            "\u0623\u0633\u064a\u0648\u0637",
            "\u0627\u0633\u064a\u0648\u0637",
        ),
        "cairo": (
            "cairo",
            "\u0627\u0644\u0642\u0627\u0647\u0631\u0629",
            "\u0642\u0627\u0647\u0631\u0629",
        ),
        "giza": (
            "giza",
            "\u0627\u0644\u062c\u064a\u0632\u0629",
            "\u062c\u064a\u0632\u0629",
        ),
        "hurghada": (
            "hurghada",
            "\u0627\u0644\u063a\u0631\u062f\u0642\u0629",
        ),
        "luxor": (
            "luxor",
            "\u0627\u0644\u0623\u0642\u0635\u0631",
            "\u0627\u0642\u0635\u0631",
        ),
        "mansoura": (
            "mansoura",
            "\u0627\u0644\u0645\u0646\u0635\u0648\u0631\u0629",
        ),
        "port said": (
            "port said",
            "port_said",
            "\u0628\u0648\u0631\u0633\u0639\u064a\u062f",
            "\u0628\u0648\u0631 \u0633\u0639\u064a\u062f",
        ),
        "sharm el sheikh": (
            "sharm el sheikh",
            "sharm_el_sheikh",
            "\u0634\u0631\u0645 \u0627\u0644\u0634\u064a\u062e",
        ),
        "suez": (
            "suez",
            "\u0627\u0644\u0633\u0648\u064a\u0633",
            "\u0633\u0648\u064a\u0633",
        ),
        "tanta": (
            "tanta",
            "\u0637\u0646\u0637\u0627",
        ),
    }

    raw = me.get("preferred_cities", "")
    if isinstance(raw, list):
        raw = ";".join(str(x) for x in raw)
    raw = str(raw or "").strip()
    cities = set()
    city_filter = False
    if raw and raw.casefold() not in {"any", "anywhere", "all", "none", "no preference"}:
        city_filter = True
        for canonical, aliases in city_aliases.items():
            if any(a.casefold() in raw.casefold() for a in aliases) and canonical.casefold() in available_cities:
                cities.add(canonical.casefold())
        cities |= {x.strip().casefold() for x in re.split(r"[,;|/]", raw) if x.strip()} & available_cities
    location_context = any(x in text for x in (
        "partners in",
        "companies in",
        "search in",
        "located in",
        " in ",
        "preferred cities",
        "preferred_cities",
        "only ",
        "within ",
        "partner location",
        "city",
        "\u0641\u064a ",
        "\u0641\u064a \u0645\u062f\u064a\u0646\u0629",
        "\u0641\u064a \u0645\u062d\u0627\u0641\u0638\u0629",
        "\u0628\u0627\u0644\u0642\u0627\u0647\u0631\u0629",
        "\u0628\u0627\u0644\u0625\u0633\u0643\u0646\u062f\u0631\u064a\u0629",
        "\u0628\u0627\u0644\u0627\u0633\u0643\u0646\u062f\u0631\u064a\u0629",
        "\u0628\u0627\u0644\u0633\u0648\u064a\u0633",
        "\u0641\u0642\u0637",
    ))

    if location_context:
        for canonical, aliases in city_aliases.items():
            if any(a.casefold() in text for a in aliases) and canonical.casefold() in available_cities:
                cities.add(canonical.casefold())
                city_filter = True
        # Explicitly requested city absent from the dataset remains a filter with no matches.
        if any(a.casefold() in text for aliases in city_aliases.values() for a in aliases):
            city_filter = True

    aliases = {
        "photography": (
            "photography",
            "photography studio",
            "photography studios",
            "photo studio",
            "photo studios",
            "\u062a\u0635\u0648\u064a\u0631",
            "\u0627\u0633\u062a\u0648\u062f\u064a\u0648 \u062a\u0635\u0648\u064a\u0631",
            "\u0627\u0633\u062a\u0648\u062f\u064a\u0648\u0647\u0627\u062a \u062a\u0635\u0648\u064a\u0631",
        ),
        "printing": (
            "printing",
            "printing company",
            "printing companies",
            "print shop",
            "\u0637\u0628\u0627\u0639\u0629",
            "\u0645\u0637\u0628\u0639\u0629",
            "\u0645\u0637\u0627\u0628\u0639",
        ),
        "digital_marketing": (
            "digital_marketing",
            "digital marketing",
            "marketing agency",
            "marketing agencies",
            "\u062a\u0633\u0648\u064a\u0642 \u0631\u0642\u0645\u064a",
            "\u0627\u0644\u062a\u0633\u0648\u064a\u0642 \u0627\u0644\u0631\u0642\u0645\u064a",
            "\u0648\u0643\u0627\u0644\u0629 \u062a\u0633\u0648\u064a\u0642",
            "\u0634\u0631\u0643\u0627\u062a \u062a\u0633\u0648\u064a\u0642",
        ),
        "influencer_marketing": (
            "influencer_marketing",
            "influencer marketing",
            "influencer agency",
            "influencer agencies",
            "influencers",
            "\u062a\u0633\u0648\u064a\u0642 \u0639\u0628\u0631 \u0627\u0644\u0645\u0624\u062b\u0631\u064a\u0646",
            "\u0627\u0644\u0645\u0624\u062b\u0631\u064a\u0646",
            "\u0645\u0624\u062b\u0631\u064a\u0646",
        ),
        "events": (
            "events",
            "event company",
            "event companies",
            "event planning",
            "\u0641\u0639\u0627\u0644\u064a\u0627\u062a",
            "\u062a\u0646\u0638\u064a\u0645 \u0641\u0639\u0627\u0644\u064a\u0627\u062a",
            "\u0634\u0631\u0643\u0627\u062a \u062a\u0646\u0638\u064a\u0645 \u0627\u0644\u0641\u0639\u0627\u0644\u064a\u0627\u062a",
        ),
        "coworking": (
            "coworking",
            "coworking space",
            "\u0645\u0633\u0627\u062d\u0627\u062a \u0639\u0645\u0644 \u0645\u0634\u062a\u0631\u0643",
            "\u0645\u0633\u0627\u062d\u0629 \u0639\u0645\u0644 \u0645\u0634\u062a\u0631\u0643\u0629",
        ),
        "logistics": (
            "logistics",
            "delivery",
            "shipping",
            "\u0644\u0648\u062c\u0633\u062a\u064a\u0627\u062a",
            "\u0627\u0644\u062e\u062f\u0645\u0627\u062a \u0627\u0644\u0644\u0648\u062c\u0633\u062a\u064a\u0629",
            "\u0634\u062d\u0646",
            "\u062a\u0648\u0635\u064a\u0644",
        ),
        "fitness": (
            "fitness",
            "gym",
            "gyms",
            "\u0644\u064a\u0627\u0642\u0629",
            "\u062c\u064a\u0645",
            "\u0635\u0627\u0644\u0629 \u0631\u064a\u0627\u0636\u064a\u0629",
        ),
        "food_beverage": (
            "food_beverage",
            "food and beverage",
            "food",
            "beverage",
            "\u0623\u063a\u0630\u064a\u0629",
            "\u0645\u0634\u0631\u0648\u0628\u0627\u062a",
            "\u0645\u0637\u0627\u0639\u0645",
        ),
        "fashion": (
            "fashion",
            "clothing",
            "apparel",
            "\u0645\u0644\u0627\u0628\u0633",
            "\u0623\u0632\u064a\u0627\u0621",
            "\u0628\u0631\u0627\u0646\u062f \u0645\u0644\u0627\u0628\u0633",
        ),
    }

    found = {
        i for i, terms in aliases.items()
        if i in INDUSTRIES
        and any(term.casefold() in text for term in terms)
    }
    explicit_found = set(found)

    excluded_industries = set()

    exclusion_phrases = (
        "exclude",
        "excluding",
        "without",
        "don't include",
        "do not include",
        "\u0627\u0633\u062a\u0628\u0639\u0627\u062f",
        "\u0627\u0633\u062a\u0628\u0639\u062f",
        "\u0628\u062f\u0648\u0646",
        "\u0645\u0627 \u062a\u0636\u0645\u0646\u0634",
        "\u0644\u0627 \u062a\u0636\u0645\u0646",
        "\u0645\u0634 \u0639\u0627\u064a\u0632",
        "\u0645\u0634 \u0639\u0627\u064a\u0632\u064a\u0646",
    )

    excluded_industries = set()

    for industry, terms in aliases.items():
        if industry not in INDUSTRIES:
            continue

        for term in terms:
            term_pattern = re.escape(term.casefold())
            for phrase in exclusion_phrases:
                pattern = (
                    re.escape(phrase.casefold())
                    + r".{0,60}"
                    + term_pattern
                )

                if re.search(pattern, text):
                    excluded_industries.add(industry)
                    break

            if industry in excluded_industries:
                break

    # An excluded industry must not remain a requested industry.
    found -= excluded_industries
    explicit_found -= excluded_industries

    # If no industry remains explicitly requested, use complementary industries.
    if not found:
        found = (
            set(COMPLEMENTARY.get((me.get("industry") or "").lower(), set()))
            & set(INDUSTRIES)
        )

    found -= excluded_industries

    strict_phrases = (
        "only ",
        "only_",
        "exclusively",
        "must have",
        "must include",
        "فقط",
        "حصريًا",
    )

    priority_phrases = (
        "prioritize",
        "prioritise",
        "prefer",
        "focus on",
        "give priority",
    )

    partner_type_phrases = (
        "photography studio",
        "photography studios",
        "photo studio",
        "photo studios",
        "digital marketing agency",
        "digital marketing agencies",
        "marketing agency",
        "marketing agencies",
        "influencer agency",
        "influencer agencies",
        "printing company",
        "printing companies",
        "print shop",
        "print shops",
        "event company",
        "event companies",
        "event planning",
        "coworking space",
        "coworking spaces",
        "logistics company",
        "logistics companies",
        "fitness center",
        "fitness centers",
        "gyms",
        "fashion companies",
        "clothing companies",
        "\u0634\u0631\u0643\u0627\u062a \u062a\u0633\u0648\u064a\u0642 \u0631\u0642\u0645\u064a",
        "\u0634\u0631\u0643\u0629 \u062a\u0633\u0648\u064a\u0642 \u0631\u0642\u0645\u064a",
        "\u0648\u0643\u0627\u0644\u0627\u062a \u062a\u0633\u0648\u064a\u0642",
        "\u0627\u0633\u062a\u0648\u062f\u064a\u0648\u0647\u0627\u062a \u062a\u0635\u0648\u064a\u0631",
        "\u0634\u0631\u0643\u0627\u062a \u062a\u0633\u0648\u064a\u0642 \u0639\u0628\u0631 \u0627\u0644\u0645\u0624\u062b\u0631\u064a\u0646",
    )

    is_priority_request = any(
        phrase in text for phrase in priority_phrases
    )

    strict = (
        bool(explicit_found)
        and (
            any(phrase in text for phrase in strict_phrases)
            or (
                not is_priority_request
                and any(
                    phrase in text
                    for phrase in partner_type_phrases
                )
            )
        )
    )

    soft = any(
        x in text
        for x in (
            "prioritize",
            "prioritise",
            "prefer",
            "focus on",
            "give priority",
        )
    )
    excluded_names = set()
    for company in COMPANIES:
        name = str(company.get("name", "")).strip()
        if name and re.search(r"(?:exclude|excluding|without|don't include|do not include|استبعد|بدون).{0,45}" + re.escape(name.casefold()), text):
            excluded_names.add(name.casefold())

    partner_size = None
    if any(x in text for x in ("small companies", "small businesses", "شركات صغيرة")):
        partner_size = "small"
    elif any(x in text for x in ("medium companies", "medium businesses", "شركات متوسطة")):
        partner_size = "medium"
    elif any(x in text for x in ("large companies", "large businesses", "شركات كبيرة")):
        partner_size = "large"
    return {
    "cities": cities,
    "city_filter": city_filter,
    "industries": found,
    "explicit_industries": explicit_found,
    "strict_industries": strict and bool(found),
    "priority_industries": found if soft else set(),
    "excluded_industries": excluded_industries,
    "excluded_names": excluded_names,
    "partner_size": partner_size,
    }


def _filter_candidates(rows, user_text="", me=None, extra=""):
    constraints = _search_constraints(user_text, me, extra)
    result = []
    for row in rows:
        score, breakdown, company = row
        industry = str(company.get("industry", "")).casefold()
        city = str(company.get("city", "")).strip().casefold()
        name = str(company.get("name", "")).strip().casefold()
        if constraints["city_filter"] and city not in constraints["cities"]:
            continue
        if industry in constraints["excluded_industries"] or name in constraints["excluded_names"]:
            continue
        if constraints["strict_industries"] and industry not in constraints["industries"]:
            continue
        if constraints["partner_size"] and str(company.get("size", "")).casefold() != constraints["partner_size"]:
            continue
        result.append(row)
    priorities = constraints["priority_industries"]
    if priorities:
        result.sort(key=lambda row: (str(row[2].get("industry", "")).casefold() in priorities, row[0]), reverse=True)
    return result



def requested_cities(user_text, me=None):
    constraints = _search_constraints(user_text, me or {})
    return {str(c.get("city", "")).strip() for c in COMPANIES
            if str(c.get("city", "")).strip().casefold() in constraints["cities"]}

def clean_profile(p, base=None):
    out = dict(base or {})
    for k in ("name", "industry", "description", "city", "size"):
        if p.get(k):
            out[k] = str(p[k]).strip()
    for k, vocab in (("target_audience", AUDIENCES), ("offers", NEEDS), ("looking_for", NEEDS)):
        if p.get(k) is not None:
            out[k] = ";".join(t for t in _norm_tokens(p[k]) if t in vocab)
    if p.get("preferred_cities") is not None:
        cities = p["preferred_cities"]
        if isinstance(cities, list):
            cities = ";".join(str(city) for city in cities)
        out["preferred_cities"] = str(cities or "").strip()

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



def requested_industries(user_text, me):
    return _search_constraints(user_text, me or {}).get("industries", set())


def execute_tool(name, args, me, user_text="", extra=""):
    if name == "search_companies":
        constraints = _search_constraints(user_text, me, extra)
        rows = _filter_candidates(ranked_candidates(me), user_text, me, extra)
        if not rows and not constraints["city_filter"] and not constraints["strict_industries"]:
            tool_industries = {str(i).casefold() for i in args.get("industries", [])}
            if tool_industries:
                rows = _filter_candidates(ranked_candidates(me, industries=tool_industries), user_text, me, extra)
        wanted = constraints["industries"] or {str(row[2].get("industry", "")).casefold() for row in rows}
        by_industry = {}
        for row in rows:
            by_industry.setdefault(str(row[2].get("industry", "")).casefold(), []).append(row)
        pool = []
        for industry in sorted(wanted):
            pool.extend(by_industry.get(industry, [])[:5])
        included = {row[2]["id"] for row in pool}
        pool.extend(row for row in rows if row[2]["id"] not in included)
        pool = pool[:10]
        return [{"id": c["id"], "name": c["name"], "industry": c["industry"], "city": c["city"],
                 "size": c.get("size", ""), "score": score, "offers": c["offers"],
                 "looking_for": c["looking_for"], "description": (c["description"] or "")[:120]}
                for score, _, c in pool]
    return {"error": f"unknown tool {name}"}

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

SYSTEM = f"""You are a business partnership agent. Find the best collaboration partners for a company.
Available industries: {INDUSTRIES}

Workflow:
1. SEARCH: call search_companies once with all relevant partner industries. The results already
   include a compatibility score computed by code, plus each company's key details.
2. SUBMIT: provide the best 5 candidates, preferring higher scores,
   but skip a candidate if it is clearly irrelevant to the user's request.

Rules:
- Never invent company facts; use only the data returned by search_companies.
- Each recommendation must include a specific reason, exactly 3 practical collaboration ideas,
  and a first outreach message of at most 60 words.
- Never use placeholders like [Name]. Address the candidate by company name and sign with the user's company name.
- Use the same language as the user's original request.
- Follow extra user instructions.
"""

def run_agent(me, user_text="", extra="", max_steps=4):
    """Search with the search tool, then generate the final recommendation JSON.

    Groq may reject a forced second tool call when the model does not emit a tool
    call. The final submission is therefore generated through llm_json, which is
    already used elsewhere in this module and does not require tool calling.
    """
    content = "Company profile:\n" + json.dumps(me, ensure_ascii=False)
    if user_text:
        content += "\n\nUser's original request:\n" + user_text
    if extra:
        content += "\n\nExtra instructions from the user (must follow):\n" + extra

    trace = []

    # STEP 1: Search candidates using the existing tool.
    try:
        resp = llm_call(
            messages=[
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": content}
            ],
            tools=OPENAI_TOOLS,
            tool_choice=_force("search_companies"),
            max_tokens=3000,
            temperature=0.3,
            extra_body={"reasoning_effort": "low"}
        )
        msg = resp.choices[0].message
        tool_calls = msg.tool_calls or []
        tool_names = [call.function.name for call in tool_calls]
        log(f"[AGENT] Search step: {tool_names or 'No tools'}")

        if msg.content and msg.content.strip():
            trace.append({"type": "thought", "text": msg.content.strip()})

        search_results = None
        for call in tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}

            trace.append({
                "type": "tool_call",
                "tool": call.function.name,
                "input": args
            })

            if call.function.name == "search_companies":
                search_results = execute_tool(call.function.name, args, me, user_text, extra)

        if search_results is None:
            log("[AGENT] search_companies was not returned by the model.")
            return {"trace": trace, "result": None}

        if not search_results:
            log("[AGENT] Search returned no candidates.")
            return {"trace": trace, "result": None}

    except Exception as e:
        log(f"[AGENT] Search failed: {repr(e)[:300]}")
        raise

    # STEP 2: Generate the equivalent of submit_recommendations as structured JSON.
    # This avoids the failing forced second tool call while preserving the same output schema.
    submit_system = """You are the final submission stage of a business collaboration agent.
Return ONLY one valid JSON object with this structure:
{
  "plan_summary": "short strategy summary",
  "recommendations": [
    {
      "company_id": "exact ID from candidates",
      "rank": 1,
      "reason": "specific reason this company fits the business and request",
      "collaboration_ideas": ["idea 1", "idea 2", "idea 3"],
      "first_message": "personalized outreach message, maximum 60 words"
    }
  ],
  "rejected": []
}
Rules:
- Use only companies and facts in the supplied candidate list. Never invent company IDs or facts.
- Recommend 5 relevant candidates when at least 5 candidates are available.
- Respect industries explicitly named by the user. If the candidate list contains suitable companies
  from each requested industry, include at least one from each requested industry before choosing a
  second company from any one industry. Fill remaining slots by compatibility score.
- Compatibility scores are computed by Python; use them as evidence, but do not invent score values.
- Copy company_id exactly from the candidate list.
- Give a specific, personalized reason for every recommendation.
- Include exactly 3 practical collaboration ideas per recommendation.
- The outreach message must be no more than 60 words and address the partner company by its actual name.
- Sign with the user's business name only when the profile contains a real name. If the profile name is
  empty or equals the default "Your business", do not write that placeholder and do not invent a name;
  omit the signature instead.
- Include company size only when it is present in the supplied candidate data; never guess it.
- Follow the user's extra instructions and use the same language as the original request.
- Return valid JSON only, without Markdown fences.
"""
    submit_user = (
        "COMPANY PROFILE:\n" + json.dumps(me, ensure_ascii=False)
        + "\n\nORIGINAL USER REQUEST:\n" + (user_text or "")
        + "\n\nEXTRA INSTRUCTIONS:\n" + (extra or "None")
        + "\n\nSEARCH RESULTS (the only allowed recommendation candidates):\n"
        + json.dumps(search_results, ensure_ascii=False)
    )

    try:
        result = llm_json(submit_system, submit_user, max_tokens=3000)
        if not isinstance(result, dict) or not isinstance(result.get("recommendations"), list):
            raise ValueError("The model returned an unexpected recommendation structure.")

        # Record this as the logical submit stage in the UI trace.
        trace.append({
            "type": "tool_call",
            "tool": "submit_recommendations",
            "input": result
        })
        log(f"[AGENT] Submitted {len(result['recommendations'])} recommendations.")
        return {"trace": trace, "result": result}

    except Exception as e:
        log(f"[AGENT] Recommendation generation failed: {repr(e)[:300]}")
        raise


# ---------------------------------------------------------------
# 4. POST-PROCESSING + FALLBACK
# ---------------------------------------------------------------

def finalize(me, result, user_text="", extra=""):
    recs, seen = [], set()
    allowed_ids = {row[2]["id"] for row in _filter_candidates(ranked_candidates(me), user_text, me, extra)}
    for r in result.get("recommendations", []):
        other = BY_ID.get(str(r.get("company_id")))
        if not other or other["id"] in seen or other["id"] not in allowed_ids:
            continue
        seen.add(other["id"])
        total, bd = score_pair(me, other)
        r.update(company_id=other["id"], name=other["name"], industry=other["industry"],
                 city=other["city"], size=other.get("size", ""), score=total, breakdown=bd)
        recs.append(r)
    recs.sort(key=lambda x: x["score"], reverse=True)
    for i, r in enumerate(recs, 1):
        r["rank"] = i
    result["recommendations"] = recs
    return result


def fallback_result(me, user_text="", top_n=5, extra=""):
    candidates = _filter_candidates(ranked_candidates(me), user_text, me, extra)
    recs = []
    for score, breakdown, company in candidates[:top_n]:
        recs.append({"rank": len(recs) + 1, "company_id": company["id"], "name": company["name"],
                     "industry": company["industry"], "city": company["city"], "size": company.get("size", ""),
                     "score": score, "breakdown": breakdown, "reason": "",
                     "collaboration_ideas": [], "first_message": ""})
    summary = ("The AI explanation service is unavailable. These partners match the available search filters and are ranked by compatibility score."
               if recs else "No companies matched the selected search filters. Try broadening the partner locations, industries, or company-size requirements.")
    return {"plan_summary": summary, "recommendations": recs, "rejected": []}

def match(me, user_text="", extra=""):
    """Run the agent once (one run at a time). Falls back to pure scoring if the LLM fails
    or the rate limit is hit - a second attempt would only burn more tokens."""
    with AGENT_LOCK:
        try:
            out = run_agent(me, user_text, extra)
            if out["result"]:
                result = finalize(me, out["result"], user_text=user_text, extra=extra)
                if result["recommendations"]:
                    return {"status": "ok", "trace": out["trace"], "result": result}
            log(f"Agent: no usable result. Last trace items: {out['trace'][-3:]}")
        except RateLimitError:
            log("Agent: rate limit, using fallback.")
        except Exception as e:
            log(f"Agent failed: {repr(e)[:300]}")
    return {
        "status": "fallback",
        "trace": [],
        "result": fallback_result(me, user_text=user_text, extra=extra)
    }

# ---------------------------------------------------------------
# 5. CONVERSATION (what the end user actually talks to)
# ---------------------------------------------------------------
SESSIONS = {}

ROUTER_SYSTEM = f"""You are the partnership agent, continuing a conversation with a business owner.
You receive: their profile, current recommendations, scored candidates, and the user's new message.

Decide ONE action and return ONLY a valid JSON object:
{{"action": "answer" | "refine", "answer": "...", "profile_updates": {{}}, "instructions": "..."}}

ACTION SELECTION:
- Use "answer" when the user asks a question, requests an explanation,
  asks why a company ranks where it does, compares companies, or asks why
  a company is missing. Answer using ONLY the provided data, including
  score_maxima and breakdowns. Maximum 80 words.
- Use "refine" when the user wants to change, narrow, expand, or personalize
  the search results in any way.

REFINEMENT:
Understand the user's intent from the meaning of their message, not only
from exact keywords or example phrases.

The user may request changes to:
- Partner industries or company types.
- Preferred partner cities or geographic areas.
- Business goals, budget, or collaboration priorities.
- Target audience or complementary needs.
- Company exclusions or inclusions.
- Company size, ranking priorities, or other supported search criteria.
- Tone or style of suggested collaboration messages.

PROFILE UPDATES:
Return ONLY the profile fields that genuinely need to change.
Preserve every other existing profile field.

Allowed profile fields:
- industry: one of {INDUSTRIES}
- target_audience: values from {AUDIENCES}
- offers and looking_for: values from {NEEDS}
- city: the location of the user's own business
- preferred_cities: preferred locations for partner companies
- goal: reach, sales, events, or credibility
- budget: low, medium, or high

CRITICAL DISTINCTIONS:
- "city" always means where the user's own business is based.
- "preferred_cities" means where the user wants to find partners.
- A request to search for partners in a different city must update
  preferred_cities, not city.
- Never change the user's business details unless the user explicitly
  asks to change those details.
- Do not invent profile information or unsupported database filters.
- If a requested criterion cannot be represented by a profile field,
  express it clearly in "instructions" so the search agent can apply it
  when supported by the existing search implementation.
- Treat explicit restrictions such as "only", "exclude", and "must have"
  as constraints, not merely preferences.
- Never claim a constraint was applied unless the returned search results
  actually satisfy it.

INSTRUCTIONS:
Provide concise English instructions describing the requested search changes.
Include all relevant constraints and priorities from the user's message.
Do not silently discard any part of the request.
Do not turn a strict requirement into a soft preference.
Do not invent companies or claim unsupported capabilities.

ANSWERS:
- Write the answer in the user's language.
- If multiple candidates have equal scores, explain that they are tied.
- Never invent reasons, scores, company details, or ranking logic.
- Return only the JSON object, without markdown or extra text.
"""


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

    if s.get("profile") is not None:
        user_text = "\n".join(
            m["content"]
            for m in s["msgs"]
            if m["role"] == "user"
        )

        constraints = _search_constraints(
            user_text=user_text,
            me=s["profile"],
        )

        out["search_filters"] = {
            "cities": sorted(constraints["cities"]),
            "city_filter": constraints["city_filter"],
            "industries": sorted(constraints["explicit_industries"]),
            "strict_industries": constraints["strict_industries"],
        }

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