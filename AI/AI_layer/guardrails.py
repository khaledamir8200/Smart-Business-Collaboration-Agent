"""
Guardrails: code that checks what the LLM wrote. The AI never invents contact details, ROI
figures or numbers; anything it writes that isn't backed by the data is removed here.
"""
import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
URL = re.compile(r"https?://\S+|www\.\S+", re.I)
PHONE = re.compile(r"(?<![\w.])\+?\d[\d\s().-]{6,}\d")
MONEY = re.compile(r"(?:[$€£]\s?\d|\d\s?(?:%|EGP|USD|LE\b)|\bEGP\s?\d|\bROI\b|\bGBP\b)", re.I)
NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")
PLACEHOLDER = re.compile(r"\[[^\]]{1,40}\]|\{[^}]{1,40}\}|<[^>]{1,40}>")


def _walk_numbers(obj, out):
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        out.add(round(float(obj), 1))
    elif isinstance(obj, dict):
        for v in obj.values():
            _walk_numbers(v, out)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _walk_numbers(v, out)
    elif isinstance(obj, str):
        for n in NUMBER.findall(obj):
            out.add(round(float(n), 1))


def numbers_supported(text, facts, max_int=5):
    """True if every number in `text` is a small count or appears in `facts`."""
    allowed = set()
    _walk_numbers(facts, allowed)
    for n in NUMBER.findall(text or ""):
        v = round(float(n), 1)
        if v in allowed or (v == int(v) and 0 <= v <= max_int):
            continue
        return False
    return True


def _digits(s):
    return re.sub(r"\D", "", s)


def _bad_sentence(sent, allowed_contacts, facts, max_int):
    reasons = []
    allowed_low = {a.lower() for a in allowed_contacts}
    allowed_digits = {_digits(a) for a in allowed_contacts if _digits(a)}
    for m in EMAIL.findall(sent):
        if m.lower() not in allowed_low:
            reasons.append("invented email")
    for m in URL.findall(sent):
        if m.rstrip(".,)").lower() not in allowed_low:
            reasons.append("invented link")
    for m in PHONE.findall(sent):
        if len(_digits(m)) >= 8 and _digits(m) not in allowed_digits and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", m.strip()):
            reasons.append("invented phone")
    if MONEY.search(sent):
        reasons.append("money / percentage / ROI claim without data")
    elif not numbers_supported(sent, facts, max_int):
        reasons.append("number not found in the data")
    return reasons


def scrub_text(text, allowed_contacts=(), facts=None, max_int=60):
    """Drop every sentence that contains something unsupported. Returns (clean, removed)."""
    removed, keep = [], []
    for sent in re.split(r"(?<=[.!?])\s+", (text or "").strip()):
        if not sent:
            continue
        why = _bad_sentence(sent, allowed_contacts, facts or {}, max_int)
        if why:
            removed.append({"text": sent, "why": why[0]})
        else:
            keep.append(sent)
    return " ".join(keep), removed


def scrub_obj(obj, allowed_contacts=(), facts=None, max_int=60):
    """Scrub every string in a nested structure. Returns (clean_obj, removed_list)."""
    removed = []

    def go(x):
        if isinstance(x, str):
            clean, rem = scrub_text(x, allowed_contacts, facts, max_int)
            removed.extend(rem)
            return clean
        if isinstance(x, list):
            return [y for y in (go(i) for i in x) if y not in ("", None, {}, [])]
        if isinstance(x, dict):
            return {k: go(v) for k, v in x.items()}
        return x

    return go(obj), removed


def has_placeholder(text):
    return bool(PLACEHOLDER.search(text or ""))
