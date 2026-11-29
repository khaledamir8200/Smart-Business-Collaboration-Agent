"""
STRATEGIST + CRITIC roles: the partnership brief.
Python computes every number, the contact block and the decision. The LLM writes only the text
(gains, how to start, 30-day plan, KPIs, risk mitigations) from a facts object. Then a second
LLM call (the Critic) checks that text against the data, and code scrubs anything unsupported.
If the LLM is down, a deterministic template brief is returned (status = "fallback").
"""
import json

from agentTrial import BY_ID, contact_of, get_weights, llm_json, need_similarity, tokens
from decisions import metrics
from guardrails import scrub_obj

GOAL_KPIS = {
    "reach": [("Content pieces published", "count of posts, reels or shoots delivered"),
              ("Reach", "views or impressions reported by the partner and our own analytics"),
              ("New followers or leads", "new followers or enquiries during the 30 days")],
    "sales": [("Leads", "enquiries that mention the partnership"),
              ("Orders from the partnership", "orders using a partner link or code"),
              ("Conversations started", "replies and meetings with the partner")],
    "events": [("Events or activations agreed", "dates confirmed with the partner"),
               ("Attendees reached", "attendance reported by the partner"),
               ("Leads collected", "sign-ups collected at the activation")],
    "credibility": [("Public mentions", "posts or features that name both brands"),
                    ("Partner introductions", "new contacts introduced by the partner"),
                    ("Meetings held", "calls or meetings completed")],
}


def need_matches(wanted, offered):
    out = []
    for w in sorted(tokens(wanted)):
        best = max(((need_similarity(w, o), o) for o in tokens(offered)), default=(0, ""))
        if best[0] >= 0.5:
            out.append({"wanted": w, "offered": best[1]})
    return out


def decide(m):
    """Proceed / negotiate / pass, from numbers only. Returns (label, reasons)."""
    s, e, r = m["score"], m["effort"], m["risk"]
    if s < 50 or r > 60:
        label = "pass"
    elif s >= 70 and e <= 50 and r <= 40:
        label = "proceed"
    else:
        label = "negotiate"
    return label, [f"Match score {s} (proceed needs 70 or more)", f"Effort {e} (proceed needs 50 or less)",
                   f"Risk {r} (proceed needs 40 or less)"]


def build_facts(me, other, weights=None):
    m = metrics(me, other, weights)
    flags = []
    if m["fractions"]["mutual_needs"] < 0.4:
        flags.append("Few of the needs of each side match, so the scope must be agreed explicitly")
    if me.get("size") != other.get("size"):
        flags.append(f"Different company sizes ({me.get('size')} and {other['size']})")
    if not m["fractions"]["same_city"]:
        flags.append("Different cities, so work may need to be remote")
    if not other.get("email"):
        flags.append("No email in our data, so first contact must go through another channel")
    w = get_weights() if weights is None else weights
    label, reasons = decide(m)
    return {"me": {k: me.get(k) for k in ("name", "industry", "description", "city", "size",
                                          "target_audience", "offers", "looking_for", "goal", "budget")},
            "partner": {k: other.get(k) for k in ("id", "name", "industry", "description", "city", "size",
                                                  "target_audience", "offers", "looking_for")},
            "score": m["score"], "breakdown": m["breakdown"], "max_points": normalize(w),
            "impact": m["impact"], "effort": m["effort"], "risk": m["risk"],
            "shared_audience": sorted(tokens(me.get("target_audience")) & tokens(other["target_audience"])),
            "you_can_get": need_matches(me.get("looking_for"), other["offers"]),
            "they_can_get": need_matches(other["looking_for"], me.get("offers")),
            "risk_flags": flags, "decision": label, "decision_reasons": reasons}, m


def normalize(w):
    from agentTrial import normalize_weights
    return normalize_weights(w)


def _fallback(facts):
    p, me = facts["partner"], facts["me"]
    gain = [f"{x['offered'].replace('_', ' ').capitalize()} from {p['name']}" for x in facts["you_can_get"]] or \
           [f"Access to {p['name']}'s audience ({', '.join(facts['shared_audience']) or p['industry']})"]
    theirs = [f"{x['offered'].replace('_', ' ').capitalize()} from {me['name']}" for x in facts["they_can_get"]] or \
             [f"Exposure to {me['name']}'s customers"]
    goal = me.get("goal") if me.get("goal") in GOAL_KPIS else "reach"
    return {
        "you_gain": gain[:3], "they_gain": theirs[:3],
        "how_to_start": f"Send {p['name']} a short intro, propose one small trial project and agree on a deadline.",
        "plan_30_days": [
            {"week": 1, "title": "Introduce", "actions": ["Send the intro message", "Book a short call"]},
            {"week": 2, "title": "Agree scope", "actions": ["Write down what each side delivers", "Agree the deadline"]},
            {"week": 3, "title": "Run a trial", "actions": ["Deliver the first small project together"]},
            {"week": 4, "title": "Review", "actions": ["Compare results with the KPIs", "Decide whether to continue"]}],
        "kpis": [{"name": n, "how_to_measure": h} for n, h in GOAL_KPIS[goal]],
        "risks": [{"risk": f, "mitigation": "Agree scope, owner and deadline in writing before starting."}
                  for f in facts["risk_flags"]] or [{"risk": "Timing clash", "mitigation": "Agree a fixed deadline."}],
    }


STRATEGIST_SYSTEM = """You are the Strategist of a partnerships team. Write a partnership brief for a small
business using ONLY the facts object. Return ONLY JSON with keys:
you_gain (list of max 3 short strings), they_gain (list of max 3), how_to_start (max 2 sentences),
plan_30_days (exactly 4 items {"week":1-4,"title":str,"actions":[1-2 short strings]}),
kpis (exactly 3 items {"name":str,"how_to_measure":str}; NO numeric targets),
risks (one item per entry of risk_flags, {"risk":str,"mitigation":str}).
Rules: never write emails, phone numbers, links, prices, percentages, ROI or revenue figures. Do not
invent facts about either company: use industries, audiences, offers and needs from the facts only.
Write in the requested language ("language" field). Keep it practical and short."""

CRITIC_SYSTEM = """You are the Critic. You receive "facts" (the only truth) and a "draft" brief.
Find every claim in the draft that the facts do not support (invented capabilities, numbers, contact
details, results, promises). Return ONLY JSON:
{"issues":[{"field":str,"claim":str,"why":str}], "revised": <the draft with those claims removed or
rewritten so only supported statements remain; same keys and structure>}.
If the draft is fully supported, return an empty issues list and the draft unchanged."""


def _valid(d):
    return (isinstance(d, dict) and isinstance(d.get("plan_30_days"), list) and len(d["plan_30_days"]) >= 1
            and isinstance(d.get("you_gain"), list) and isinstance(d.get("they_gain"), list))


def _merge(base, new):
    """Take LLM fields only if they have the right shape; otherwise keep the template's."""
    out = dict(base)
    for k, typ in (("you_gain", list), ("they_gain", list), ("how_to_start", str),
                   ("plan_30_days", list), ("kpis", list), ("risks", list)):
        if isinstance(new.get(k), typ) and new.get(k):
            out[k] = new[k]
    return out


def generate_brief(me, partner_id, weights=None, language="en", use_llm=True):
    other = BY_ID[partner_id]
    facts, m = build_facts(me, other, weights)
    contact = contact_of(other)
    allowed = [v for v in contact.values() if v]
    text = _fallback(facts)
    status, critic = "fallback", {"checked": False, "issues": [], "removed": []}

    if use_llm:
        try:
            draft = llm_json(STRATEGIST_SYSTEM, json.dumps({"language": language, "facts": facts},
                                                           ensure_ascii=False), 2500)
            if _valid(draft):
                text, status = _merge(text, draft), "ok"
                try:
                    rev = llm_json(CRITIC_SYSTEM, json.dumps({"facts": facts, "draft": text}, ensure_ascii=False), 3000)
                    critic["checked"], critic["issues"] = True, rev.get("issues") or []
                    if isinstance(rev.get("revised"), dict):
                        text = _merge(text, rev["revised"])
                except Exception as e:
                    print("Critic failed, using code scrub only:", e)
        except Exception as e:
            print("Brief LLM failed, using template:", e)

    text, removed = scrub_obj(text, allowed, facts)    # deterministic safety net, always runs
    critic["removed"] = removed
    if not text.get("how_to_start") or not text.get("plan_30_days"):
        text, status = _merge(_fallback(facts), text), "fallback"
    label, reasons = decide(m)
    contact_view = {k: (v if v else "Not in our data") for k, v in contact.items()}
    return {"partner": {k: other[k] for k in ("id", "name", "industry", "city", "size")},
            "score": m["score"], "breakdown": m["breakdown"], "max_points": facts["max_points"],
            "contact": contact_view, "contact_available": {k: bool(v) for k, v in contact.items()},
            "contact_tip": None if contact["email"] else
            "No email in our data. Try the company's public page or a direct message on its social profile.",
            **text, "metrics": {k: m[k] for k in ("impact", "effort", "risk", "impact_label",
                                                 "effort_label", "risk_label")},
            "decision": {"label": label, "reasons": reasons},
            "status": status, "explanations_available": status == "ok", "critic": critic,
            "assumptions": ["Impact, effort and risk are transparent heuristics, not predictions.",
                            "No revenue or ROI figures are estimated in this version."]}
