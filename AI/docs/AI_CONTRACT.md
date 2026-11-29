# AI layer contract (for the backend and frontend teammates)

The AI layer is plain Python functions. **No files, no database, no HTTP inside it.** The backend gives it
data in, stores what comes out. Import from the folder: `import agentTrial as ai`, `import decisions`, etc.
Everything is JSON-serialisable. Run `python test_offline.py` to see all of it working without a key.

## 1. What the backend must provide
| Need | How | Notes |
|---|---|---|
| Companies | `ai.set_companies(rows)` at startup and after every upload | `rows` = list of dicts with keys `id, name, industry, description, target_audience, city, size, offers, looking_for, email, phone, website, source`. Multi-values are `;`-separated lowercase tokens (`gen_z;students`). Missing contact = empty string. |
| Weights | `ai.set_weights(dict)` (process default) or pass `weights=` per call | Five keys: `industry_fit, audience_overlap, same_city, mutual_needs, similar_size`. Any non-negative numbers; they are rescaled to add up to 100. **Save them in your DB**; the AI layer never writes files. |
| Conversation state | `state = ai.new_state()` per user; store the dict as JSON | `chat_state` updates it in place; save it again after each call. |
| LLM key | env `GROQ_API_KEY`, `LLM_MODEL=openai/gpt-oss-120b` | Free tier rate-limits are retried automatically. |

`set_weights` changes a process-wide default. With several users at once, pass `weights=` explicitly to
`generate_brief`, `decisions`, `rerank` (they all accept it). The agent search (`chat_state`) uses the default.

## 2. Functions
| Function | In | Out | Used by endpoint |
|---|---|---|---|
| `ai.chat_state(state, message, hints=None)` | state dict, text, `{goal,budget,city}` | `{mode, reply, profile, status, trace, result}` | `/chat` |
| `briefs.generate_brief(me, partner_id, weights=None, language="en")` | profile, id | Brief (below) | `/brief` |
| `decisions.decisions(me, partner_ids=None, weights=None, language="en")` | | Decisions (below) | `/decisions` |
| `decisions.rerank(me, weights=None, city=None, industry=None, min_score=0, limit=5, exclude_ids=())` | | `{weights, results[]}` | `/rerank` |
| `writer.write_message(me, partner_id, channel, language, tone, extra="")` | channel `email|whatsapp|linkedin`, language `en|ar`, tone `formal|friendly|casual` | Message (below) | `/message` |
| `csv_upload.parse_csv(raw_bytes)` | CSV bytes | `{accepted[], rejected[], warnings[]}`; **nothing saved**, you store `accepted` then call `set_companies` | `/upload` |
| `learning.feedback_row(me, partner, label, event, source="user")` | label 1 good / 0 bad | row dict to store | `/feedback`, pipeline moves |
| `learning.learn_weights(rows, current_weights)` | stored rows | `{updated, weights, before, learned, samples, simulated_share, reason}`; you save `weights` | `/learn` |
| `learning.simulate_feedback_rows(me, n)` | | demo rows (`source="simulated"`) | demo only |
| `ai.score_pair(me, company, weights=None)` | | `(total, breakdown)` | anywhere |

`me` = the profile object returned in `chat_state(...)["profile"]` (keep it with the user).
Stage rule for the Track board (your code): move to `replied|meeting|active` -> store `feedback_row(..., 1)`;
`closed` without ever replying -> `feedback_row(..., 0)`; user dismisses a card -> `feedback_row(..., 0)`.
`demo_store.py` shows exactly this with JSON files.

## 3. Output shapes (real keys)
**profile**: `name, industry, description, city, size, target_audience, offers, looking_for, goal?, budget?`

**chat_state -> result.recommendations[]**: `rank, company_id, name, industry, city, score, breakdown{5 keys}, reason, collaboration_ideas[3], first_message`; plus `result.plan_summary`, `result.rejected[]`. `trace[]` = `{type:"thought"|"tool_call", ...}` for the live-feed screen (available after the run, not streamed).

**Brief**: `partner{id,name,industry,city,size}, score, breakdown{}, max_points{}, contact{email,phone,website}` (value is the text `"Not in our data"` when missing), `contact_available{}, contact_tip, you_gain[], they_gain[], how_to_start, plan_30_days[{week,title,actions[]}], kpis[{name,how_to_measure}], risks[{risk,mitigation}], metrics{impact,effort,risk,*_label}, decision{label:"proceed|negotiate|pass", reasons[]}, status, explanations_available, critic{checked,issues[],removed[]}, assumptions[]`

**Decisions**: `weights{}, heuristics{}, partners[{partner_id,name,industry,city,score,breakdown,impact,effort,risk,impact_label,effort_label,risk_label,quadrant:"do_first|plan|quick_win|later",priority,priority_rank}], recommendation{text,start_with[ids],facts,status,explanations_available}`. Matrix axes: x = `effort`, y = `impact`.

**Rerank result row**: `rank, rank_change (+ moved up), company_id, name, industry, city, size, score, breakdown`

**Message**: `partner_id, partner_name, channel, language, tone, direction:"rtl|ltr", subject, body, mailto (or null), contact{}, checklist[], status, explanations_available`

## 4. Rules the AI layer guarantees (frontend can rely on them)
* `status: "fallback"` / `explanations_available: false` -> show the "explanations unavailable" badge; numbers are still valid.
* Contact details always come from the data, never from the LLM. Missing = `"Not in our data"`.
* The LLM never writes numbers, ROI, percentages, emails, phones or links that are not in the data (code removes them; `critic.removed` lists what was dropped).
* Impact / effort / risk are transparent heuristics (formulas in `decisions.py`), not predicted ROI.
* Errors: `chat_state` never raises; it returns `mode:"error"`. The other functions raise `KeyError` for an unknown `partner_id`, so validate ids first.
