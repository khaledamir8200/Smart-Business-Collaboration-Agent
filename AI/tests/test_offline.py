"""
Offline tests (no Groq key, no internet): a scripted fake LLM stands in for the model.
Run:  python -m pytest -q test_offline.py      (or: python test_offline.py)
"""
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

import agentTrial as core
import api
import briefs
import csv_upload
import decisions as dec
import evaluate
import demo_store as store
import learning
import writer
from fastapi.testclient import TestClient

TMP = Path(tempfile.mkdtemp())
store.DATA_DIR = TMP
for name in ("PIPE_PATH", "FB_PATH", "WEIGHTS_PATH", "SETTINGS_PATH", "UPLOAD_PATH"):
    setattr(store, name, TMP / (name + ".json"))

ME_TEXT = {"name": "Sandstone Apparel", "industry": "fashion", "city": "Cairo", "size": "small", "goal": "reach",
           "target_audience": "gen_z;young_adults", "offers": "apparel;brand_visibility",
           "looking_for": "photography;social_media", "description": "Streetwear brand"}
ME = core.clean_profile(ME_TEXT)
TOP = core.ranked_candidates(ME, limit=1)[0][2]

BEHAVIOUR = {"fail_llm": False, "bad_numbers": False, "placeholder": False}


def _resp(content=None, tool_calls=None):
    msg = NS(content=content, tool_calls=tool_calls,
             model_dump=lambda exclude_none=True: {"role": "assistant", "content": content or ""})
    return NS(choices=[NS(message=msg)])


def fake_llm_call(**kw):
    if BEHAVIOUR["fail_llm"]:
        raise RuntimeError("LLM down")
    msgs = kw["messages"]
    system, user = msgs[0]["content"], msgs[-1]["content"]
    if "tools" in kw:   # scripted agent: submit the top-3 straight away
        if any(m.get("role") == "tool" for m in msgs if isinstance(m, dict)):
            return _resp("done")
        recs = [{"company_id": c["id"], "rank": i, "reason": "Good fit.", "collaboration_ideas": ["a", "b", "c"],
                 "first_message": "Hi"} for i, (_, _, c) in enumerate(core.ranked_candidates(ME, limit=3), 1)]
        call = NS(id="1", function=NS(name="submit_recommendations",
                                      arguments=json.dumps({"plan_summary": "Plan.", "recommendations": recs})))
        return _resp("", [call])
    if system.startswith("You convert"):
        return _resp(json.dumps(ME_TEXT))
    if "ONE short recommendation" in system:
        facts = json.loads(user.split("\n", 1)[1] if user.startswith("{") is False else user)["facts"]
        names = " and ".join(f["name"] for f in facts["start_with"])
        extra = " This will bring 300 new customers." if BEHAVIOUR["bad_numbers"] else ""
        return _resp(json.dumps({"text": f"Start with {names}: best fit.{extra}"}))
    if "Strategist" in system:
        return _resp(json.dumps({"you_gain": ["Lookbook and reels"], "they_gain": ["A fashion client"],
                                 "how_to_start": "Send an intro. Email us at invented@fake.com. Revenue will grow 40%.",
                                 "plan_30_days": [{"week": i, "title": f"W{i}", "actions": ["Do it"]} for i in range(1, 5)],
                                 "kpis": [{"name": "Reach", "how_to_measure": "views"}],
                                 "risks": [{"risk": "Timing", "mitigation": "Fix a deadline"}]}))
    if "Critic" in system:
        d = json.loads(user)["draft"]
        return _resp(json.dumps({"issues": [{"field": "how_to_start", "claim": "x", "why": "unsupported"}], "revised": d}))
    if "first outreach message" in system:
        body = "Hi [Name], we love your work." if BEHAVIOUR["placeholder"] else \
            f"Hi {TOP['name']} team, we are {ME['name']}. Could we do a trial shoot? Best, {ME['name']}"
        return _resp(json.dumps({"subject": "Collab", "body": body}))
    if "continuing a conversation" in system:
        return _resp(json.dumps({"action": "answer", "answer": "Because of audience fit."}))
    raise AssertionError("unexpected prompt: " + system[:60])


core.llm_call = fake_llm_call
client = TestClient(api.app)


def test_weights_are_a_parameter():
    assert core.normalize_weights({"industry_fit": 0, "audience_overlap": 0, "same_city": 0, "mutual_needs": 0,
                                   "similar_size": 0}) == core.DEFAULT_WEIGHTS
    w = core.normalize_weights({"industry_fit": 10, "audience_overlap": 10, "same_city": 10, "mutual_needs": 10, "similar_size": 10})
    assert abs(sum(w.values()) - 100) < 0.1
    s_default, _ = core.score_pair(ME, TOP)
    s_city_only, _ = core.score_pair(ME, TOP, {"same_city": 100, "industry_fit": 0, "audience_overlap": 0,
                                               "mutual_needs": 0, "similar_size": 0})
    assert s_default != s_city_only and s_city_only in (0, 100)
    a = dec.rerank(ME, {"audience_overlap": 90}, limit=50)["results"]
    b = dec.rerank(ME, {"industry_fit": 90}, limit=50)["results"]
    assert [r["score"] for r in a] != [r["score"] for r in b]

def test_synonyms_raise_needs_score():
    v1 = core.score_pair(ME, TOP, synonyms=False)[1]["mutual_needs"]
    v2 = core.score_pair(ME, TOP)[1]["mutual_needs"]
    assert v2 >= v1
    assert core.need_similarity("photography", "video_production") == 0.7
    assert core.need_similarity("social_media", "social_media") == 1.0


def test_contacts_never_reach_the_llm_tools():
    d = core.execute_tool("get_company_details", {"company_id": TOP["id"]}, ME)
    assert "email" not in d and "phone" not in d
    assert set(core.contact_of(TOP)) == {"email", "phone", "website"}


def test_decisions_numbers_guard():
    ok = dec.decisions(ME)
    assert ok["recommendation"]["status"] == "ok" and len(ok["partners"]) == 5
    assert all(p["effort_label"] in ("Low", "Medium", "High") for p in ok["partners"])
    BEHAVIOUR["bad_numbers"] = True
    bad = dec.decisions(ME)
    BEHAVIOUR["bad_numbers"] = False
    assert bad["recommendation"]["status"] == "fallback" and "300" not in bad["recommendation"]["text"]
    BEHAVIOUR["fail_llm"] = True
    assert dec.decisions(ME)["recommendation"]["status"] == "fallback"
    BEHAVIOUR["fail_llm"] = False


def test_brief_critic_and_scrub():
    br = briefs.generate_brief(ME, TOP["id"])
    assert br["status"] == "ok" and br["critic"]["checked"]
    text = json.dumps({k: v for k, v in br.items() if k != "critic"}, ensure_ascii=False)
    assert "invented@fake.com" not in text and "40%" not in text
    assert any("email" in r["why"] or "percentage" in r["why"] for r in br["critic"]["removed"])
    assert br["decision"]["label"] in ("proceed", "negotiate", "pass") and br["decision"]["reasons"]
    BEHAVIOUR["fail_llm"] = True
    fb = briefs.generate_brief(ME, TOP["id"])
    BEHAVIOUR["fail_llm"] = False
    assert fb["status"] == "fallback" and not fb["explanations_available"] and len(fb["plan_30_days"]) == 4


def test_missing_contact_is_not_invented():
    noemail = next(c for c in core.COMPANIES if not c.get("phone"))
    br = briefs.generate_brief(ME, noemail["id"])
    assert br["contact"]["phone"] == "Not in our data"


def test_message_placeholders_rejected():
    ok = writer.write_message(ME, TOP["id"], "email", "en", "friendly")
    assert ok["status"] == "ok" and ok["mailto"] and "[" not in ok["body"]
    BEHAVIOUR["placeholder"] = True
    bad = writer.write_message(ME, TOP["id"], "whatsapp", "ar", "casual")
    BEHAVIOUR["placeholder"] = False
    assert bad["status"] == "fallback" and bad["direction"] == "rtl" and bad["subject"] == "" and "[" not in bad["body"]


def test_csv_upload():
    good = ("name,industry,description,target_audience,city,size,offers,looking_for,email\n"
            "Test Photo,photography,Photos,gen z,cairo,small,photography,clients,bad-email\n"
            "Test Photo,photography,Photos,gen z,cairo,small,photography,clients,\n"
            ",fashion,No name,,,,,,\n")
    r = csv_upload.parse_csv(good)
    assert len(r["accepted"]) == 1 and len(r["rejected"]) == 2
    assert any("invalid email" in w for w in r["warnings"])
    assert csv_upload.parse_csv("a,b\n1,2")["rejected"][0]["reason"].startswith("Missing columns")
    store.save_uploaded(r["accepted"])
    assert any(c["source"] == "upload" for c in core.COMPANIES)
    store.reset_uploads()
    assert not any(c["source"] == "upload" for c in core.COMPANIES)


def test_learning_is_pure_and_pipeline_demo_store():
    store.upsert("u1", ME, TOP["id"], "contacted")
    store.upsert("u1", ME, TOP["id"], "replied")
    p = store.get_pipeline("u1")
    assert p["kpis"]["replies"] == {"done": 1, "target": 1} and len(store.feedback_rows("u1")) == 1
    assert learning.learn_weights(store.feedback_rows(), core.get_weights())["updated"] is False
    rows = learning.simulate_feedback_rows(ME, n=40)
    r = learning.learn_weights(rows, core.get_weights())
    assert r["updated"] and abs(sum(r["weights"].values()) - 100) < 0.2 and r["simulated_share"] == 1.0
    assert core.get_weights() == core.DEFAULT_WEIGHTS          # learning did not touch global state


def test_state_in_state_out_and_set_companies():
    st = core.new_state()
    out = core.chat_state(st, "I run a streetwear brand in Cairo", {"goal": "reach"})
    assert out["mode"] == "new" and st["profile"]["goal"] == "reach" and len(st["msgs"]) == 2
    json.dumps(st)                                              # state is JSON-serialisable
    keep = list(core.COMPANIES)
    core.set_companies(keep[:10])
    assert len(core.COMPANIES) == len(core.BY_ID) == 10
    core.set_companies(keep)


def test_api_end_to_end():
    r = client.post("/chat", json={"session_id": "s1", "message": "I run a streetwear brand in Cairo",
                                   "goal": "reach", "budget": "medium"}).json()
    assert r["mode"] == "new" and r["status"] == "ok" and len(r["result"]["recommendations"]) == 3
    assert r["profile"]["goal"] == "reach"
    pid = r["result"]["recommendations"][0]["company_id"]
    assert client.post("/brief", json={"session_id": "s1", "partner_id": pid}).json()["partner"]["id"] == pid
    assert len(client.post("/decisions", json={"session_id": "s1"}).json()["partners"]) == 5
    rr = client.post("/rerank", json={"session_id": "s1", "weights": {"audience_overlap": 80}, "city": "Cairo"}).json()
    assert all(x["city"] == "Cairo" for x in rr["results"])
    assert client.post("/message", json={"session_id": "s1", "partner_id": pid, "channel": "linkedin"}).json()["channel"] == "linkedin"
    assert client.put("/pipeline", json={"session_id": "s1", "partner_id": pid, "stage": "contacted"}).json()["summary"]["contacted"] == 1
    assert client.put("/pipeline", json={"session_id": "s1", "partner_id": pid, "stage": "nope"}).status_code == 400
    assert client.post("/brief", json={"session_id": "zzz", "partner_id": pid}).status_code == 400
    s = client.put("/settings", json={"weights": {"industry_fit": 50, "audience_overlap": 20, "same_city": 10,
                                                  "mutual_needs": 10, "similar_size": 10}, "brand_voice": "casual"}).json()
    assert s["weights"]["industry_fit"] == 50 and s["brand_voice"] == "casual"
    client.put("/settings", json={"weights": core.DEFAULT_WEIGHTS})
    up = client.post("/upload", files={"file": ("x.csv", b"name,industry\nA,fashion\n")}).json()
    assert up["imported"] == 0
    assert client.get("/health").json()["ok"]
    store.reset_uploads()


def test_agent_fallback_when_llm_down():
    BEHAVIOUR["fail_llm"] = True
    out = core.match(ME)
    BEHAVIOUR["fail_llm"] = False
    assert out["status"] == "fallback" and len(out["result"]["recommendations"]) == 5


def test_evaluation_runs():
    import random
    evaluate.PATH = TMP / "eval_set.json"
    evaluate.init(10)
    data = json.loads(evaluate.PATH.read_text())
    rnd = random.Random(3)
    for d in data:
        for c in d["candidates"]:
            c["relevant"] = c["industry"] in core.COMPLEMENTARY.get(d["profile"]["industry"], set()) and rnd.random() < .8
    evaluate.PATH.write_text(json.dumps(data))
    mean = evaluate.evaluate(5)
    assert {"random", "industry_only", "keyword_v1", "weighted_v2"} <= set(mean)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
