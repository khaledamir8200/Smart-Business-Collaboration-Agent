"""
LEARNING (AI layer, pure functions: no files, no database).
The backend stores outcome rows; this module turns them into better weights.

  feedback_row(me, partner, label, event)   -> one row to store      (label 1 = good outcome, 0 = bad)
  learn_weights(rows, current_weights)      -> {updated, weights, ...}  (backend saves the new weights)
  simulate_feedback_rows(me, n)             -> demo rows, source="simulated"

Model: logistic regression (scikit-learn) on the five criterion fractions. Its coefficients are BLENDED
(30%) into the current weights so one noisy outcome cannot flip the ranking.
"""
import random

from agentTrial import CRITERIA, fractions, normalize_weights, ranked_candidates

POSITIVE_STAGES = {"replied", "meeting", "active"}


def feedback_row(me, partner, label, event, source="user"):
    return {"partner_id": partner["id"], "label": int(label), "event": event, "source": source,
            "features": fractions(me, partner)}


def simulate_feedback_rows(me, n=24, seed=1):
    """DEMO ONLY: invented outcomes from a hidden preference (audience + needs matter most)."""
    rnd = random.Random(seed)
    hidden = {"industry_fit": .15, "audience_overlap": .40, "same_city": .10, "mutual_needs": .30, "similar_size": .05}
    pool = [c for _, _, c in ranked_candidates(me, limit=40)]
    rows = []
    for c in rnd.sample(pool, min(n, len(pool))):
        fr = fractions(me, c)
        p = 0.1 + 0.8 * sum(hidden[k] * fr[k] for k in CRITERIA)
        rows.append(feedback_row(me, c, rnd.random() < p, "simulated outcome", "simulated"))
    return rows


def learn_weights(rows, current_weights, min_samples=10, blend=0.3):
    before = normalize_weights(current_weights)
    ys = [r["label"] for r in rows]
    if len(rows) < min_samples or len(set(ys)) < 2:
        return {"updated": False, "samples": len(rows), "weights": before,
                "reason": f"Need at least {min_samples} outcomes with both positive and negative results"}
    X = [[r["features"][k] for k in CRITERIA] for r in rows]
    try:
        from sklearn.linear_model import LogisticRegression
        coef = LogisticRegression(C=1.0, class_weight="balanced", max_iter=500).fit(X, ys).coef_[0]
        method = "logistic regression (scikit-learn)"
    except ImportError:
        pos = [x for x, y in zip(X, ys) if y]
        neg = [x for x, y in zip(X, ys) if not y]
        coef = [sum(p[i] for p in pos) / len(pos) - sum(n[i] for n in neg) / len(neg) for i in range(len(CRITERIA))]
        method = "difference of means"
    learned = normalize_weights({k: max(float(c), 0) + 0.05 for k, c in zip(CRITERIA, coef)})
    new = normalize_weights({k: (1 - blend) * before[k] + blend * learned[k] for k in CRITERIA})
    return {"updated": True, "samples": len(rows), "method": method, "before": before, "learned": learned,
            "weights": new, "simulated_share": round(sum(r.get("source") == "simulated" for r in rows) / len(rows), 2)}
