"""
Evaluation: does the scoring engine put RELEVANT partners in the top 5?  (your proof for the AI-method score)

Step 1  python evaluate.py --init          writes eval_set.json: 5 test businesses x 10 candidate partners
                                           (shuffled, scores hidden, so labelling is blind)
Step 2  open eval_set.json, set "relevant": true / false for every candidate  (about 10-15 minutes;
        two teammates labelling independently and agreeing is even better)
Step 3  python evaluate.py                 prints precision@5 per method and saves eval_results.json

Methods compared: random | industry only | keyword v1 (exact words) | weighted v2 (synonyms, default
weights) | learned (current Settings weights, only if they differ from the defaults).
Candidates are the pool; each method ranks the pool and we count relevant ones in its top 5.
Use --pool-size 5 --k 3 for a lighter 25-pair version.
"""
import argparse
import json
import random
from pathlib import Path

from agentTrial import (AUDIENCES, COMPANIES, DEFAULT_WEIGHTS, INDUSTRIES, NEEDS, clean_profile,
                        get_weights, ranked_candidates, score_pair)

PATH = Path(__file__).parent / "eval_set.json"
PERSONAS = [
    ("Streetwear brand", "fashion", "Cairo", ["gen_z", "young_adults"], ["apparel", "brand_visibility"], ["photography", "social_media"]),
    ("Juice bar", "food_beverage", "Giza", ["students", "foodies"], ["beverages"], ["events", "delivery"]),
    ("Boutique gym", "fitness", "Cairo", ["fitness_enthusiasts", "young_adults"], ["training", "venues"], ["influencer_marketing", "events"]),
    ("Campus events team", "events", "Cairo", ["students", "gen_z"], ["events", "venues"], ["sponsorship", "printing"]),
    ("Coworking space", "coworking", "Alexandria", ["professionals", "creatives"], ["venues"], ["events", "social_media"]),
]


def _pick(vocab, wanted, k=2):
    got = [w for w in wanted if w in vocab]
    return got or list(vocab)[:1]


def personas():
    out = []
    for name, ind, city, aud, offers, looking in PERSONAS:
        if ind not in INDUSTRIES:
            continue
        out.append(clean_profile({"name": name, "industry": ind, "city": city, "size": "small",
                                  "target_audience": _pick(AUDIENCES, aud), "offers": _pick(NEEDS, offers),
                                  "looking_for": _pick(NEEDS, looking), "description": name}))
    return out


def methods(me, rnd):
    w_def = DEFAULT_WEIGHTS
    out = {
        "random": lambda c: rnd.random(),
        "industry_only": lambda c: score_pair(me, c, {**{k: 0 for k in w_def}, "industry_fit": 1})[0],
        "keyword_v1": lambda c: score_pair(me, c, w_def, synonyms=False)[0],
        "weighted_v2": lambda c: score_pair(me, c, w_def)[0],
    }
    cur = get_weights()
    if any(abs(cur[k] - w_def[k]) > 0.5 for k in w_def):
        out["learned"] = lambda c: score_pair(me, c, cur)[0]
    return out


def init(pool_size):
    rnd = random.Random(42)
    data = []
    for me in personas():
        pool, order = [], []
        for name, fn in methods(me, rnd).items():
            if name != "random":
                order.append([c for _, c in sorted(((fn(c), c) for c in COMPANIES), key=lambda x: -x[0])])
        order.append(rnd.sample(COMPANIES, len(COMPANIES)))
        i = 0
        while len(pool) < pool_size and i < len(COMPANIES):
            for lst in order:                    # round-robin over the methods' top results
                c = lst[i]
                if c["id"] not in {p["id"] for p in pool} and len(pool) < pool_size:
                    pool.append(c)
            i += 1
        rnd.shuffle(pool)
        data.append({"profile": me, "candidates": [
            {"id": c["id"], "name": c["name"], "industry": c["industry"], "city": c["city"], "size": c["size"],
             "target_audience": c["target_audience"], "offers": c["offers"], "looking_for": c["looking_for"],
             "relevant": None} for c in pool]})
    PATH.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"Wrote {PATH.name}: {len(data)} businesses x {pool_size} candidates. Fill in every \"relevant\" with true/false.")


def evaluate(k):
    data = json.loads(PATH.read_text())
    if any(c["relevant"] is None for d in data for c in d["candidates"]):
        raise SystemExit("Some candidates still have \"relevant\": null. Label them all first.")
    from agentTrial import BY_ID
    totals, per = {}, []
    for d in data:
        me, cands = d["profile"], d["candidates"]
        rel = {c["id"]: bool(c["relevant"]) for c in cands}
        row = {"business": me["name"], "relevant_in_pool": sum(rel.values())}
        for name, fn in methods(me, random.Random(0)).items():
            if name == "random":
                rnd, vals = random.Random(1), []
                for _ in range(300):
                    ids = rnd.sample(list(rel), len(rel))[:k]
                    vals.append(sum(rel[i] for i in ids) / k)
                p = sum(vals) / len(vals)
            else:
                ranked = sorted(rel, key=lambda i: -fn(BY_ID[i]))[:k]
                p = sum(rel[i] for i in ranked) / k
            row[name] = round(p, 2)
            totals.setdefault(name, []).append(p)
        per.append(row)
    mean = {n: round(sum(v) / len(v), 3) for n, v in totals.items()}
    print(f"\nPrecision@{k} (higher is better)\n" + "-" * 60)
    names = list(mean)
    print(f"{'business':<22}" + "".join(f"{n:>15}" for n in names))
    for r in per:
        print(f"{r['business']:<22}" + "".join(f"{r[n]:>15}" for n in names))
    print(f"{'MEAN':<22}" + "".join(f"{mean[n]:>15}" for n in names))
    Path("eval_results.json").write_text(json.dumps({"k": k, "mean": mean, "per_business": per}, indent=1))
    return mean


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--init", action="store_true")
    ap.add_argument("--pool-size", type=int, default=10)
    ap.add_argument("--k", type=int, default=5)
    a = ap.parse_args()
    init(a.pool_size) if a.init else evaluate(a.k)
