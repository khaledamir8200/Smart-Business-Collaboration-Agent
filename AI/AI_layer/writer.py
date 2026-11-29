"""
WRITER role: outreach message by channel, language and tone. The LLM sees NO contact details;
code adds them from the data. Placeholders and invented contact info are rejected, with a template fallback.
"""
import json
from urllib.parse import quote

from agentTrial import BY_ID, contact_of, llm_json
from briefs import need_matches
from guardrails import has_placeholder, scrub_text

CHANNELS = {"email": "an email of 60-100 words", "whatsapp": "a WhatsApp message of max 45 words, no subject",
            "linkedin": "a LinkedIn message of max 60 words, no subject"}
TONES = {"formal": "formal and respectful", "friendly": "warm and friendly", "casual": "casual and short"}

WRITER_SYSTEM = """You write a first outreach message from a small business to a possible partner.
Use ONLY the facts. Address the partner company by name and sign with the sender's company name.
Mention one concrete thing we want from them and one thing we offer, taken from the facts.
End with one clear next step (a short call or a small trial). No placeholders like [Name], no links,
no email addresses, no phone numbers, no prices, no promises of results.
Return ONLY JSON: {"subject": "...", "body": "..."} (subject empty for WhatsApp and LinkedIn)."""


def _template(me, p, channel, language, tone, ask, offer):
    if language == "ar":
        greet = {"formal": "السادة فريق", "friendly": "مرحباً فريق", "casual": "أهلاً فريق"}[tone]
        body = (f"{greet} {p['name']},\nنحن في {me['name']} نحب عملكم في مجال {p['industry'].replace('_', ' ')}. "
                f"نبحث عن تعاون يشمل {ask}، ونستطيع تقديم {offer}. هل يمكننا تحديد مكالمة قصيرة أو تجربة صغيرة؟\n"
                f"مع التحية،\n{me['name']}")
        subject = f"فكرة تعاون بين {me['name']} و{p['name']}"
    else:
        greet = {"formal": "Dear", "friendly": "Hi", "casual": "Hey"}[tone]
        body = (f"{greet} {p['name']} team,\nWe are {me['name']} and we like your work in "
                f"{p['industry'].replace('_', ' ')}. We are looking for help with {ask}, and we can offer {offer}. "
                f"Could we set up a short call or a small trial project?\n"
                f"{'Best regards' if tone == 'formal' else 'Best'},\n{me['name']}")
        subject = f"Collaboration idea: {me['name']} and {p['name']}"
    return {"subject": subject if channel == "email" else "", "body": body}


def write_message(me, partner_id, channel="email", language="en", tone="friendly", extra="", use_llm=True):
    p = BY_ID[partner_id]
    channel = channel if channel in CHANNELS else "email"
    tone = tone if tone in TONES else "friendly"
    language = "ar" if language == "ar" else "en"
    get = [x["wanted"].replace("_", " ") for x in need_matches(me.get("looking_for"), p["offers"])] or \
          [t.replace("_", " ") for t in (me.get("looking_for") or "").split(";") if t][:1] or ["a partnership"]
    give = [x["offered"].replace("_", " ") for x in need_matches(p["looking_for"], me.get("offers"))] or \
           [t.replace("_", " ") for t in (me.get("offers") or "").split(";") if t][:1] or ["brand visibility"]
    ask, offer = ", ".join(get[:2]), ", ".join(give[:2])
    contact = contact_of(p)
    allowed = [v for v in contact.values() if v]
    msg, status = None, "fallback"

    if use_llm:
        facts = {"sender": {k: me.get(k) for k in ("name", "industry", "description", "city", "offers", "looking_for")},
                 "partner": {k: p[k] for k in ("name", "industry", "description", "city")},
                 "we_want_from_them": get, "we_offer_them": give}
        req = (f"Write {CHANNELS[channel]} in {'Arabic' if language == 'ar' else 'English'}, tone: {TONES[tone]}. "
               f"{('Extra instruction: ' + extra) if extra else ''}")
        for _ in range(2):
            try:
                d = llm_json(WRITER_SYSTEM, req + "\n" + json.dumps(facts, ensure_ascii=False), 700)
                body = scrub_text(str(d.get("body", "")), [], {}, max_int=100)[0]
                if body and not has_placeholder(body) and p["name"] in body and me["name"] in body:
                    subj = scrub_text(str(d.get("subject", "")), [], {}, 100)[0] if channel == "email" else ""
                    msg, status = {"subject": subj, "body": body}, "ok"
                    break
            except Exception as e:
                print("Writer LLM failed:", e)
                break
    msg = msg or _template(me, p, channel, language, tone, ask, offer)
    email = contact["email"]
    mailto = (f"mailto:{email}?subject={quote(msg['subject'])}&body={quote(msg['body'])}"
              if channel == "email" and email else None)
    return {"partner_id": partner_id, "partner_name": p["name"], "channel": channel, "language": language,
            "tone": tone, "direction": "rtl" if language == "ar" else "ltr", **msg, "status": status,
            "explanations_available": status == "ok", "mailto": mailto,
            "contact": {k: (v or "Not in our data") for k, v in contact.items()},
            "checklist": ["Name is correct", "Offer is clear", "Next step is clear"]}
