# AI layer: technical documentation

This document explains how the AI layer works inside: what each part does, the formulas, the rules that keep the
output trustworthy, and the known limits. For setup and commands see `README.md`. For exact function signatures
and JSON shapes see `AI_CONTRACT.md`.

---

## 1. What the AI layer is (and is not)

The AI layer is a set of plain Python functions that turn a free-text business description into:

1. a structured **profile**,
2. a ranked list of **partner recommendations** with reasons and a first message,
3. a **partnership brief** (fit, benefits, 30-day plan, KPIs, risks, a proceed / negotiate / pass decision),
4. **decisions** (impact, effort and risk per partner),
5. **outreach messages** by channel, language and tone.

It is an *agent*: a language model decides which tools to call (search, score, read details) and when to submit
its answer. It is **not** trained. The language model is a pre-trained model reached through Groq's free API. The
company CSV is a database that the agent searches, not training data.

It contains no web server, database or file writing. The backend gives it data and stores what it returns.

---

## 2. Architecture

```
Frontend (React)
     |
Backend  ----  stores: companies, user state, weights, uploads, pipeline
     |
     |  calls Python functions (or the demo api.py over HTTP)
     v
+--------------------------------------------------------------------+
|  AI layer                                                          |
|                                                                    |
|  agentTrial.py   Scout       intake -> agent loop -> follow-up     |
|  decisions.py    Analyst     impact / effort / risk, rerank        |
|  briefs.py       Strategist  brief text      + Critic review       |
|  writer.py       Writer      outreach messages                     |
|  guardrails.py               deterministic safety net              |
|  learning.py                 outcomes -> better weights            |
|  csv_upload.py               validate uploaded company CSV         |
|                                                                    |
|  Python decides: scores, ranking inputs, IDs, contacts, numbers    |
|  LLM writes:     profile, reasons, ideas, plan text, messages      |
+--------------------------------------------------------------------+
     |
Groq API (openai/gpt-oss-120b)          companies (from CSV or database)
```

The roles Scout, Analyst, Strategist, Writer and Critic are **one model with different prompts**. Say this
honestly in the pitch.

---

## 3. Life of one `/chat` request

1. **Intake.** The first message is sent to the model with a prompt that asks for a JSON profile
   (`name, industry, description, target_audience, city, size, offers, looking_for`). The form `hints`
   (`goal, budget, city, name`) are merged over the model's answer. Python then cleans the profile so values
   come only from the vocabulary found in the company data. If the model cannot tell what the business does,
   it returns a question and the mode is `clarify`.
2. **Agent loop.** The model gets the profile and four tools. It searches, scores, reads details and finally
   calls `submit_recommendations`. At most 20 steps.
3. **Finalize (code).** Python replaces the score, breakdown, name, industry and city of every recommendation
   with its own values, drops any company ID that is not in the data, removes duplicates and renumbers the ranks.
4. **Answer.** The result is returned with `status: "ok"` and the `trace` of tool calls.
5. **Fallback.** If the agent fails or returns nothing usable, the result is the top five companies by score only,
   with `status: "fallback"`.

Later messages in the same conversation go to the **follow-up router** (section 6).

A full first run makes about 20 model calls and can take a minute or more.

---

## 4. Data

### 4.1 Company columns

`id, name, industry, description, target_audience, city, size, offers, looking_for, email, phone, website, source`

* `id` is a string. `size` is `small`, `medium` or `large`.
* Multi-values (`target_audience`, `offers`, `looking_for`) are `;`-separated lowercase tokens, for example `gen_z;students`.
* Missing contact details are empty strings. `source` is `sample`, `real` or `uploaded`.
* The backend gives the data to the AI layer with `set_companies(rows)` at startup and after every upload.

### 4.2 Controlled vocabulary

At startup the layer reads the data and builds three lists: `INDUSTRIES`, `AUDIENCES` and `NEEDS`. The prompts tell
the model to use only those words, and Python enforces it again. See yours with:

```powershell
python -c "import agentTrial as a; print(a.INDUSTRIES); print(a.AUDIENCES); print(a.NEEDS)"
```

If you change the data, the vocabulary changes with it. Then re-check `SYNONYM_GROUPS` (section 5.3).

---

## 5. Scoring engine (rules, no learning)

The score of a pair (your business, a company) is a number from 0 to 100 made of five criteria.

| Criterion | Default points | Value from 0 to 1 |
|---|---|---|
| `industry_fit` | 35 | 1 if the company's industry is complementary to yours (fixed table), else 0 |
| `audience_overlap` | 25 | shared audience words / size of the smaller audience list (exact words) |
| `same_city` | 15 | 1 if the cities are equal and yours is known, else 0 |
| `mutual_needs` | 15 | average of two directions (below) |
| `similar_size` | 10 | 1 if the sizes are equal, else 0 |

Score = sum of (value x points). Python computes it; the LLM never does.

### 5.1 Complementary industries

A fixed table (`_PAIRS` in `agentTrial.py`), made symmetric. Examples: fashion pairs with events, digital marketing,
photography, logistics, influencer marketing, printing and fitness. An industry that appears in no pair has
`industry_fit = 0` with everything (the CSV upload warns about this).

### 5.2 Mutual needs

```
mutual_needs = ( soft_overlap(what I look for, what they offer)
               + soft_overlap(what they look for, what I offer) ) / 2
```

`soft_overlap` takes the smaller list of words and, for each word, finds its best match in the other list, then
averages. The match between two words (`need_similarity`):

| Situation | Value |
|---|---|
| identical words | 1.0 |
| both words in the same synonym group | 0.7 |
| share a word piece longer than 3 letters (for example `event_planning`, `event_space`) | 0.5 |
| otherwise | 0 |

Example of how the two directions interact: if everything you want is offered (1.0) but nothing they want is
something you offer (0), you get (1.0 + 0) / 2 x 15 = **7.5 points**.

### 5.3 Synonym groups

`SYNONYM_GROUPS` in `agentTrial.py` is a list of sets of words that mean nearly the same thing
(for example `photography`, `video_production`, `content_creation`). **They must match your vocabulary.** A word that is
in no group only matches an identical word. After changing the data or the groups, run the offline tests.

### 5.4 Weights are a parameter

The five default points (35, 25, 15, 15, 10) can be changed per call (`weights=`), per process
(`set_weights`) or by the learning loop. Any non-negative numbers are accepted and rescaled to add up to 100.
Settings sliders, the "Decide" what-if and `rerank` all use this.

### 5.5 Worked example

A small Cairo fashion brand for Gen Z, and a small Cairo digital-marketing agency for Gen Z:
industry fit 35 + audience 25 + same city 15 + mutual needs 7.5 + same size 10 = **92.5**.

Known weakness: keyword matching. Two words that mean the same thing but are in no synonym group score 0.
The planned fix is multilingual embeddings (not built; heavy install).

---

## 6. The agent and the conversation

### 6.1 Tools

| Tool | What it does |
|---|---|
| `search_companies(industries[])` | The best 6 companies per industry, ranked by score in code |
| `score_match(company_id)` | The score and breakdown of one company |
| `get_company_details(company_id)` | Description, audience, city, size, offers, looking_for |
| `submit_recommendations(plan_summary, recommendations[], rejected[])` | The final structured answer |

Each recommendation has `rank, company_id, reason, collaboration_ideas[3], first_message`. The model also lists
`rejected` companies with a reason (a good demo moment).

### 6.2 Guardrails inside the agent

* Scores, names, industries and cities in the final answer always come from Python.
* A company ID that does not exist is dropped.
* If the model fails, `match()` returns a score-only result and sets `status: "fallback"`.

### 6.3 Conversation state and modes

State is a small JSON dictionary: `{profile, msgs, result, hints}`. `new_state()` creates it; `chat_state(state,
message, hints)` updates it in place; the backend stores it.

| `mode` | Meaning |
|---|---|
| `new` | First message understood; recommendations returned |
| `clarify` | The model needs one more detail; `reply` is the question |
| `answer` | A follow-up question was answered from the data (why is #1 first, why is X missing...) |
| `refined` | The user asked for a change ("only Giza", "exclude X"); the agent ran again |
| `error` | Something failed; `reply` is a polite message. `chat_state` never raises. |

For a follow-up, a router prompt decides `answer` (reply from the data only) or `refine` (update profile fields
and re-run the agent with a short instruction).

---

## 7. Decisions (Analyst): impact, effort, risk

All numbers are plain formulas in `decisions.py`. They are **heuristics, not predictions**.

```
impact (0-100) = 0.7 x score + 0.3 x (100 x audience overlap)
effort (0-100) = 10 + 25 if different city + 15 per size step apart
                 + 30 x (1 - mutual needs) + 10 if no email in our data
risk   (0-100) = 5 + 30 x (1 - industry fit) + 25 x (1 - audience overlap)
                 + 10 per size step apart + 10 if no email in our data
priority       = impact - 0.5 x effort - 0.3 x risk
```

Quadrants (matrix: x = effort, y = impact): `do_first` (impact >= 70 and effort <= 40), `plan` (impact >= 70),
`quick_win` (effort <= 40), `later`. Labels: impact High >= 70, Medium >= 50; effort Low <= 33, Medium <= 55;
risk Low <= 20, Medium <= 40.

The model writes only the short recommendation sentence from these numbers. The text is checked by the
guardrails; if it fails, a code template is used.

`rerank` re-sorts the candidates with new weights in pure Python and reports `rank_change`
(positive = moved up). No model call, so it is instant.

---

## 8. Brief (Strategist and Critic)

1. Python builds **facts**: scores, breakdown, maximum points, matched needs, metrics, contact availability.
2. The **Strategist** prompt turns the facts into text: what each side gains, how to start, a 30-day plan
   (4 weeks), KPIs and risks.
3. The **Critic** prompt receives the facts and the draft, lists issues and may return a revised draft.
4. The **code scrub** (`guardrails.py`) always runs, even if the model parts fail.
5. The **decision** is computed from numbers only:
   * `pass` if score < 50 or risk > 60
   * `proceed` if score >= 70 and effort <= 50 and risk <= 40
   * otherwise `negotiate`

The response includes `critic.checked`, `critic.issues` and `critic.removed` (what the scrub dropped).
If the model parts fail, the brief is still returned from a template with `status: "fallback"`.
Missing contact details are shown as `"Not in our data"` plus a short tip.

---

## 9. Writer

`write_message(me, partner_id, channel, language, tone, extra)`

* Channels: `email` (60 to 100 words, with a subject), `whatsapp` (up to 45 words), `linkedin`.
* Languages: `en` and `ar`. Tones: `formal`, `friendly`, `casual`.
* The result is accepted only if the body names both businesses and has no placeholder such as `[Name]`.
  It tries twice, then uses a template.
* For email, a `mailto` link is built only when the partner's email exists in the data.
* Returns `direction` (`rtl` for Arabic) and a short checklist for the user.

---

## 10. Guardrails (`guardrails.py`)

Deterministic code that checks every generated sentence in briefs, messages and recommendation text. A sentence is
**dropped** if it contains:

* an email, phone number or link that is not the partner's own contact in the data,
* a money, percentage or ROI claim (`$`, `%`, `EGP`, `ROI`...),
* a number that is not in the facts (small counts up to a limit are allowed),
* a placeholder in brackets (messages only).

What was dropped is returned in `critic.removed`, so you can show it or log it.

These rules protect credibility. They do **not** check every kind of claim: for example, a model could still say a
company offers a service that is not in its `offers` field. The brief's Critic checks claims against the facts; the
text produced inside `/chat` has no Critic pass (see section 17).

---

## 11. Learning loop

* Every outcome becomes a row (`feedback_row`): the five criterion values plus a label, 1 for good (replied,
  meeting, active) and 0 for bad (dismissed, or closed without a reply).
* `learn_weights(rows, current_weights)` needs at least 10 outcomes with both labels. It fits a logistic regression
  (scikit-learn, `class_weight="balanced"`), turns the coefficients into new weights and **blends 70 percent old,
  30 percent new**, so one session cannot swing the ranking.
* The backend stores the new weights. The AI layer never writes them.
* `simulate_feedback_rows` creates demo outcomes. `simulated_share` in the result says how many rows were simulated.
  Say so in the demo.

---

## 12. CSV upload

`parse_csv(raw_bytes)` validates and cleans a company file and **saves nothing**. It returns
`{accepted[], rejected[], warnings[]}`; the backend stores `accepted` and calls `set_companies`.

* Required columns: `name, industry, description, target_audience, city, size, offers, looking_for`
  (a few aliases such as `audience` and `needs` are accepted).
* Rejected rows: missing name or industry, or a duplicate of an existing (name, city) pair.
* Cleaned with a warning: unknown size becomes `small`; invalid emails and phones are removed; websites get
  `https://`.
* Warnings for words that are not in the current vocabulary, and for industries with no complement rule.
* At most 2,000 rows are read.

---

## 13. Evaluation

`evaluate.py` creates a labelled set: 5 sample businesses with shuffled candidates and the scores hidden. You mark
each candidate relevant or not. The script then reports **precision@k** for:

| Method | Meaning |
|---|---|
| `random` | Baseline: random order (averaged over 300 draws) |
| `industry_only` | Only the industry-fit criterion |
| `keyword_v1` | All criteria, exact keyword matching |
| `weighted_v2` | All criteria with synonym-aware needs (the current method) |
| `learned` | Appears only when the saved weights differ from the defaults |

Results are saved to `eval_results.json`. The numbers depend on who labels; say how many labels and labelers you
used.

---

## 14. LLM configuration

| Variable | Default | Meaning |
|---|---|---|
| `GROQ_API_KEY` or `LLM_API_KEY` | none | The key (`LLM_API_KEY` wins if both are set) |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` | Any OpenAI-compatible provider works |
| `LLM_MODEL` | `openai/gpt-oss-120b` | Must support tool calls. Groq model names change often. |

All model calls go through `llm_call` in `agentTrial.py`:

* 60-second timeout per call; up to 4 attempts.
* On a per-minute rate limit it prints the reason, waits (15 s, 30 s, 45 s) and retries.
* On a **daily** limit it stops at once, because waiting does not help.
* On a timeout or network error it retries after 3 seconds.
* It prints one progress line per call and keeps a counter, `USAGE = {"calls", "tokens"}`.

`llm_json(system, user, max_tokens)` asks for one JSON object and parses it. Different steps use different token
limits (for example 1500 for intake, 2500 and 3000 for the brief and the Critic, 700 for a message, 4000 for the
agent). `gpt-oss-120b` is a reasoning model, so part of each limit is spent on its thinking. If a call returns empty
text and the status is `fallback`, raise the limit for that call.

### Free-tier limits

Check https://console.groq.com/settings/limits. The Groq documentation listed about 30 requests per minute, 1,000
per day, 8,000 tokens per minute and 200,000 tokens per day for `openai/gpt-oss-120b` when this was written. A full
`/chat` run makes about 20 calls. Read the `total so far` token count in the server window to measure your own cost.
Cache the demo outputs.

---

## 15. Statuses and errors

| Where | Value | Meaning |
|---|---|---|
| `chat_state` | `status: ok / fallback / error` | Agent worked / scores only / the turn failed (`mode: error`) |
| brief, decisions, message | `status: ok / fallback` | Model text used / template used |
| brief, decisions, message | `explanations_available` | Show the "explanations unavailable" badge when false |
| any | `"Not in our data"` | A contact value that is missing |

`chat_state` never raises. The other functions raise `KeyError` for an unknown `partner_id`; validate IDs first.

---

## 16. Testing

**Offline (no key):** `python -m pytest -q test_offline.py` gives 13 passing tests. They run the code with a scripted
fake LLM and cover: weights and normalisation, synonyms, contacts never reaching the model, guardrails and the
Critic scrub, the fallback paths, CSV upload, learning, the pipeline, evaluation and every demo endpoint.

**Live (needs a key):** these are not covered by the offline tests, so test them by hand with `/docs`:

| Check | Pass looks like |
|---|---|
| `/chat` | `status: ok`, five recommendations, profile has the form's `city` |
| Follow-up "why is #1 first?" | `mode: answer`, uses only numbers from the data |
| Follow-up "only Giza" | `mode: refined`, every result in Giza |
| `/brief` | `status: ok`, `critic.checked: true`, no invented contact |
| `/decisions` | `recommendation.status: ok` |
| `/message` in `en` and `ar` | `status: ok`, no placeholder, `direction` correct |
| Token cost | the last `total so far` line of the `[LLM]` output |

---

## 17. Known limitations

* **Keyword matching.** Needs that are in no synonym group only match identical words. Companies often *look for*
  things like `brand_clients`, while a brand *offers* products. Unless a synonym group connects them, that direction
  scores 0, which caps `mutual_needs` at half. Check your data and adjust the groups.
* **Ties.** Several companies can have the same score. The agent chooses the order. Do not describe it as alphabetical
  or any other rule.
* **No Critic in `/chat`.** The reasons, ideas and first message in `/chat` are checked for invented numbers and
  contacts only, not for invented services.
* **Intake is not deterministic.** The same sentence can give a slightly different profile. Hints fix known fields.
* **Non-streaming feed.** `trace` is available only after the run ends.
* **Process-wide default weights.** With many users, pass `weights=` explicitly.
* **Free-tier rate limits** and changing model names.
* **Arabic.** Output quality depends on the model; the template fallback is basic.

---

## 18. How to extend it

| Goal | What to change |
|---|---|
| New industry | Add it to the data and to `_PAIRS` in `agentTrial.py` (else its `industry_fit` is 0) |
| New need word | Add it to the data; add it to a group in `SYNONYM_GROUPS` if it has synonyms |
| Different scoring balance | Pass `weights=` or call `set_weights`; the learning loop can adjust them |
| Another LLM provider | Set `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` (it must support tool calls) |
| Real data | Mark rows `source = real`; use `parse_csv` for uploads |
| Better matching | Replace keyword similarity with multilingual embeddings (for example `sentence-transformers`) |
| Spreadsheet or CRM data | Write a connector that produces the company rows, then call `set_companies` |
