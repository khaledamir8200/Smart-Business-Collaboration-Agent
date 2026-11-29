# Smart Business Collaboration Agent: AI layer

An AI "partnerships team" for startups and local businesses in Egypt. The user describes their business in plain
language (English or Arabic). The AI layer finds collaboration partners, explains why each one fits, writes a
partnership brief with a 30-day plan, and drafts the first message.

This repository folder is **the AI layer only**. It is plain Python: no database, no web framework inside it.
The backend teammate calls its functions; the frontend teammate shows the results.

* Free stack only: Groq (`openai/gpt-oss-120b`), FastAPI (demo only), scikit-learn, CSV and JSON files.
* Nothing is trained. A pre-trained LLM does the reasoning; the CSV is a database, not training data.
* Numbers, scores, company IDs and contact details always come from Python code, never from the LLM.
* Demo data is synthetic. Always call it **sample data** in the demo and pitch.

Other documents:

| File | Read it for |
|---|---|
| `AI_LAYER_DOCS.md` | How everything works inside (scoring, agent, guardrails, limits) |
| `AI_CONTRACT.md` | Exact function inputs and outputs (for the backend and frontend teammates) |

---

## 1. Setup (Windows PowerShell)

Python 3.10 or newer. From the project folder:

```powershell
cd E:\Smart-Business-Collaboration-Agent
.\.venv\Scripts\Activate.ps1        # if PowerShell blocks it: Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
cd AI
python -m pip install -r requirements.txt
```

**Data.** The code needs `companies.csv` in the same folder.

```powershell
python add_contacts.py              # you already have companies.csv: adds fake email/phone/website (makes a backup)
python make_sample_data.py          # you have no data: creates 80 sample companies (never overwrites without --force)
```

**API key.** Get a free key at https://console.groq.com/keys (it starts with `gsk_`). Never put it in a file or in git.

```powershell
$env:GROQ_API_KEY="gsk_your_key_here"
$env:LLM_MODEL="openai/gpt-oss-120b"
```

> **Important:** these variables live only in the terminal window where you typed them. A new window means
> setting them again. To store the key once for your Windows user, run `setx GROQ_API_KEY "gsk_your_key_here"`
> and then open a **new** terminal.

Check that the key is there:

```powershell
if ($env:GROQ_API_KEY) { "key length: " + $env:GROQ_API_KEY.Length } else { "NOT set" }
```

---

## 2. Verify it works (in this order)

**Step 1. Offline tests (no key needed, no internet).** They use a scripted fake LLM, so they prove the code logic.
They do not prove that the prompts work with the real model.

```powershell
python -m pytest -q test_offline.py          # expected: 13 passed
```

**Step 2. One real run with Groq.** Profile, then agent, then a follow-up question.

```powershell
python agentTrial.py
```

Good result: a profile, `Status: ok`, five ranked companies, a sensible follow-up answer, and a line
`LLM usage this run: {...}`. `Status: fallback` means the AI step failed and only scores are shown.
Read the lines printed above it to see why.

**Step 3. The demo API.**

```powershell
python -m uvicorn api:app --reload --port 8000
```

Open http://127.0.0.1:8000/docs (not `/`, the demo API has no home page). The server window prints one line
per model call, for example `[LLM] call 7: 4.2s, 3100 tokens (total so far 18300)`. A full `/chat` run makes about
20 calls and can take a minute or more.

Try these routes in order. Use the same `session_id` and a `company_id` copied from the `/chat` answer:

```json
POST /chat      { "session_id": "t1", "message": "I run a small streetwear brand in Cairo launching a summer collection. I want to reach Gen Z on a small budget.", "goal": "reach", "budget": "low", "city": "Cairo" }
POST /brief     { "session_id": "t1", "partner_id": "212", "language": "en" }
POST /decisions { "session_id": "t1" }
POST /rerank    { "session_id": "t1", "weights": { "audience_overlap": 80 } }
POST /message   { "session_id": "t1", "partner_id": "212", "channel": "email", "language": "en", "tone": "friendly" }
```

Try an Arabic message too: `عندي براند هدوم شبابي صغير في القاهرة وعايز أوصل لشباب الجامعات`.

What to check in the answers:

* `status` is `"ok"`. If it is `"fallback"`, the AI text step failed and a template was used. Numbers are still valid.
* `/brief`: `critic.checked` is `true`; missing contact details say `"Not in our data"`.
* `/message`: no `[Name]` style placeholder in the body; `direction` is `rtl` for Arabic.

The demo API keeps sessions in memory. When the server restarts (and `--reload` restarts it every time you save a
file), call `/chat` again, or you will get `Unknown session_id`.

---

## 3. Use it from your own code (backend teammate)

```python
import agentTrial as ai, briefs, decisions, writer

ai.set_companies(rows)                       # rows from your database (see AI_CONTRACT.md for the columns)
state = ai.new_state()                       # one per user; store it as JSON
out = ai.chat_state(state, "I run a small streetwear brand in Cairo...",
                    hints={"goal": "reach", "budget": "low", "city": "Cairo", "name": "Sandstone"})
me = out["profile"]                          # keep this with the user
brief = briefs.generate_brief(me, out["result"]["recommendations"][0]["company_id"])
msg = writer.write_message(me, "212", channel="whatsapp", language="ar", tone="casual")
```

`hints` come from the onboarding form. `name` is used to sign the outreach messages; without it they are signed
"Your business". Sessions, weights and uploaded data are stored by the backend; the AI layer never writes files.

---

## 4. Files

| File | Role | What it does |
|---|---|---|
| `agentTrial.py` | Scout | Data loading, scoring, agent loop, intake (text to profile), follow-up chat, `llm_call` |
| `decisions.py` | Analyst | Impact / effort / risk formulas, recommendation, `rerank` |
| `briefs.py` | Strategist + Critic | Partnership brief: Python numbers, LLM text, Critic review, code scrub |
| `writer.py` | Writer | First message by channel, language (EN/AR) and tone, with a template fallback |
| `guardrails.py` | | Removes invented emails, phones, links, ROI/percent claims and unsupported numbers |
| `csv_upload.py` | | Validates and cleans an uploaded CSV (saves nothing) |
| `learning.py` | | Turns outcomes (replied, dismissed...) into better scoring weights with scikit-learn |
| `evaluate.py` | | Precision@k of five ranking methods on a hand-labelled set (proof for AI Methodology) |
| `dashboard.py` | | Streamlit analytics: `python -m streamlit run dashboard.py` |
| `add_contacts.py`, `make_sample_data.py`, `contacts.py` | | Data helpers |
| `test_offline.py` | | 13 offline tests |
| `api.py`, `demo_store.py` | Demo only | Example FastAPI app and JSON-file storage. The backend teammate replaces these. |

---

## 5. Troubleshooting

| You see | Cause | Fix |
|---|---|---|
| `401 - Invalid API Key` | No key in this terminal window (a new window forgets it), or a wrong key | Set `$env:GROQ_API_KEY` again; the key starts with `gsk_`. Also clear `$env:LLM_API_KEY` and `$env:LLM_BASE_URL` if set. |
| `404` / "model not found" | Groq renamed or retired the model | List the models your key can use and set `$env:LLM_MODEL` to a tool-capable one |
| `404 Not Found` on `http://127.0.0.1:8000/` | The demo API has no home page | Open `/docs` |
| `429` and `[LLM] RATE LIMIT ... (TPM)` | Too many tokens in one minute | The code waits and retries by itself. Wait a minute between runs. |
| `429` and `... (TPD)` | Daily token limit used up | Waiting a minute does not help. It resets daily; or use a second key. |
| `/chat` seems frozen | A slow Groq call, or no progress lines | Watch the server window for `[LLM] ...` lines. A call that gets no answer fails after 60 seconds and is retried. |
| `status: "fallback"` | The agent or the explanation step failed | Read the `Agent failed...` or `[LLM]` lines printed before it. Scores are still valid. |
| City is empty in the profile | The model did not find a city in the text | Send `city` as a hint from the onboarding form (hints override the model) |
| `Unknown session_id` (400) | The demo API restarted and forgot the session | Call `/chat` again |
| `uvicorn` or `streamlit` "not recognized" | Not on PATH | Use `python -m uvicorn ...` and `python -m streamlit ...` |
| Scores look tied | Many near-identical companies in the data | Normal with synthetic data; the agent picks the order. Real data varies more. |

---

## 6. Groq free tier: plan for the limits

The free tier is small and the limits change, so check your own numbers at https://console.groq.com/settings/limits.
When this was written, the Groq documentation listed about 30 requests per minute, 1,000 requests per day,
8,000 tokens per minute and 200,000 tokens per day for `openai/gpt-oss-120b`. One agent run makes about 20 model
calls, and each call resends the growing conversation.

* Run every demo scenario once before the presentation and save the output.
* Keep the fallback mode ready (no key, or any LLM failure, returns scores only).
* Do not run many tests in a row on the day of the demo.

---

## 7. Evaluation (your AI Methodology proof)

```powershell
python evaluate.py --init --pool-size 5 --k 3     # writes eval_set.json (5 businesses x 5 shuffled candidates, scores hidden)
# open eval_set.json and set every "relevant" to true or false (ideally two people)
python evaluate.py --k 3                           # precision@3 for: random, industry_only, keyword_v1, weighted_v2
```

Use `--pool-size 10 --k 5` (the default) for the full version.

---

## 8. Honest limits (say these in the pitch)

* Scoring is rule-based and transparent. It is not machine-learned.
* Impact, effort and risk are heuristics (formulas in `decisions.py`), not predicted ROI. No revenue figure is estimated.
* Learning from outcomes is real code, but in the demo the outcomes are simulated (`simulated_share` says so).
* Synonym groups in `agentTrial.py` must match **your** vocabulary. Check it with
  `python -c "import agentTrial as a; print(a.NEEDS)"`. Needs that are in no group only match when identical.
* The text the agent writes in `/chat` (reasons, ideas, first message) has no Critic pass. The brief does.
* The agent feed is built from `trace` after the run ends. There is no live streaming yet.
* Arabic output comes from the LLM. The template fallback is basic. The right-to-left layout is a frontend job.
* Live Groq behaviour depends on the free tier and can change.
