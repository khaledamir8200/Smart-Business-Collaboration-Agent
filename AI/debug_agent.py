import json
import agentTrial as a

print("NEEDS:", a.NEEDS)
print("INDUSTRIES:", a.INDUSTRIES)

me = a.clean_profile({
    "name": "Your business", "industry": "fashion", "city": "Cairo", "size": "small",
    "description": "A small streetwear brand launching a summer collection.",
    "target_audience": "gen_z", "offers": "apparel;merchandise",
    "looking_for": "social_media;influencers", "goal": "reach", "budget": "low",
})
print("PROFILE:", me)

out = a.run_agent(me, "I run a small streetwear brand in Cairo launching a summer collection. "
                      "I want to reach Gen Z on a small budget.")

print("\n--- TRACE ---")
for t in out["trace"]:
    print(t["type"], json.dumps(t, ensure_ascii=False)[:400])

print("\n--- RESULT ---")
print("result is None:", out["result"] is None)
if out["result"]:
    ids = [r.get("company_id") for r in out["result"].get("recommendations", [])]
    print("submitted ids:", ids)
    print("ids found in data:", [i in a.BY_ID for i in ids])
    print("after finalize:", len(a.finalize(me, out["result"])["recommendations"]))