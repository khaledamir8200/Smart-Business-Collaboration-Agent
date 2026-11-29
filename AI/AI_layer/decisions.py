"""
ANALYST role: impact / effort / risk per partner, the recommendation, and re-ranking.
Everything numeric is plain Python (transparent heuristics, NOT predicted ROI).
The LLM only writes the recommendation sentence from these numbers; code checks it.

  impact (0-100) = 0.7 * score + 0.3 * audience overlap
  effort (0-100) = 10 + 25 if different city + 15 per size step apart
                   + 30 * (1 - mutual needs) + 10 if no email in our data
  risk   (0-100) = 5 + 30 * (1 - industry fit) + 25 * (1 - audience overlap)
                   + 10 per size step apart + 10 if no email in our data
"""
import json

from agentTrial import (BY_ID, COMPANIES, fractions, get_weights, llm_json,
                        normalize_weights, ranked_candidates, score_pair)
from guardrails import numbers_supported

SIZE_ORDER = {"small": 0, "medium": 1, "large": 2}
HEURISTICS = {
    "impact": "0.7 x match score + 0.3 x audience overlap",
    "effort": "rises with a different city, a size gap, weak mutual needs and missing email",
    "risk": "rises with weak industry fit, low audience overlap, a size gap and missing email",
}


def size_gap(me, other):
    return abs(SIZE_ORDER.get(me.get("size"), 0) - SIZE_ORDER.get(other.get("size"), 0))


def _level(v, low, high):
    return "Low" if v <= low else "Medium" if v <= high else "High"


def metrics(me, other, weights=None):
    w = get_weights() if weights is None else normalize_weights(weights)
    total, bd = score_pair(me, other, w)
    fr = fractions(me, other)
    gap, no_email = size_gap(me, other), 0 if other.get("email") else 1
    impact = round(0.7 * total + 0.3 * 100 * fr["audience_overlap"], 1)
    effort = round(min(100, 10 + 25 * (1 - fr["same_city"]) + 15 * gap
                       + 30 * (1 - fr["mutual_needs"]) + 10 * no_email), 1)
    risk = round(min(100, 5 + 30 * (1 - fr["industry_fit"]) + 25 * (1 - fr["audience_overlap"])
                     + 10 * gap + 10 * no_email), 1)
    quadrant = ("do_first" if impact >= 70 and effort <= 40 else
                "plan" if impact >= 70 else "quick_win" if effort <= 40 else "later")
    return {"partner_id": other["id"], "name": other["name"], "industry": other["industry"],
            "city": other["city"], "score": total, "breakdown": bd, "fractions": fr,
            "impact": impact, "effort": effort, "risk": risk,
            "impact_label": "High" if impact >= 70 else "Medium" if impact >= 50 else "Low",
            "effort_label": _level(effort, 33, 55), "risk_label": _level(risk, 20, 40),
            "quadrant": quadrant, "priority": round(impact - 0.5 * effort - 0.3 * risk, 1)}


def rerank(me, weights=None, city=None, industry=None, min_score=0, limit=5, exclude_ids=()):
    """Pure Python re-ranking with the user's weights (Settings sliders / Decide what-if)."""
    w = get_weights() if weights is None else normalize_weights(weights)
    base = {c["id"]: i for i, (_, _, c) in enumerate(ranked_candidates(me, weights=get_weights()), 1)}
    rows = []
    for s, bd, c in ranked_candidates(me, weights=w):
        if c["id"] in exclude_ids or (city and c["city"].lower() != city.lower()):
            continue
        if industry and c["industry"] != industry or s < min_score:
            continue
        rows.append({"company_id": c["id"], "name": c["name"], "industry": c["industry"],
                     "city": c["city"], "size": c["size"], "score": s, "breakdown": bd})
    rows = rows[:limit]
    for i, r in enumerate(rows, 1):
        r["rank"] = i
        r["rank_change"] = base.get(r["company_id"], i) - i   # + moved up, - moved down
    return {"weights": w, "results": rows}


def _template_text(top, others):
    names = " and ".join(t["name"] for t in top)
    sc = " and ".join(str(t["score"]) for t in top)
    lvl = f"{top[0]['effort_label'].lower()} effort and {top[0]['risk_label'].lower()} risk"
    txt = f"Start with {names}. They have the best balance of fit (score {sc}), with {lvl}."
    return txt


RECO_SYSTEM = """You write ONE short recommendation (max 45 words) telling a business owner which
partners to contact first. Use ONLY the facts given. Quote scores exactly as given. Do NOT add any other
numbers, percentages, money, ROI or promises. Mention the partner names from start_with.
Write in the requested language (digits stay 0-9). Return ONLY JSON: {"text": "..."}"""


def decisions(me, partner_ids=None, weights=None, language="en", use_llm=True, top_n=5):
    w = get_weights() if weights is None else normalize_weights(weights)
    if partner_ids:
        cands = [BY_ID[i] for i in partner_ids if i in BY_ID]
    else:
        cands = [c for _, _, c in ranked_candidates(me, limit=top_n, weights=w)]
    rows = sorted((metrics(me, c, w) for c in cands), key=lambda r: r["score"], reverse=True)
    by_pri = sorted(rows, key=lambda r: r["priority"], reverse=True)
    for i, r in enumerate(by_pri, 1):
        r["priority_rank"] = i
    top = by_pri[:2]
    facts = {"start_with": [{k: t[k] for k in ("name", "score", "impact_label", "effort_label",
                                              "risk_label", "quadrant")} for t in top],
             "other_partners": [{"name": r["name"], "score": r["score"]} for r in by_pri[2:]]}
    text, status = (_template_text(top, by_pri[2:]) if top else "No partners to compare yet."), "fallback"
    if use_llm and top:
        try:
            d = llm_json(RECO_SYSTEM, json.dumps({"language": language, "facts": facts}, ensure_ascii=False), 300)
            cand = str(d.get("text", "")).strip()
            if cand and all(t["name"] in cand for t in top) and numbers_supported(cand, facts):
                text, status = cand, "ok"
        except Exception as e:
            print("Recommendation LLM failed, using template:", e)
    for r in rows:
        r.pop("fractions")
    return {"weights": w, "heuristics": HEURISTICS, "partners": rows,
            "recommendation": {"text": text, "start_with": [t["partner_id"] for t in top],
                               "facts": facts, "status": status,
                               "explanations_available": status == "ok"}}
