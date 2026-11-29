"""
CSV upload VALIDATION (AI layer, pure): parse_csv(raw) -> accepted / rejected / warnings. Nothing is saved
here; the backend stores the accepted rows. A startup brings its own partner list. Validated, normalised, de-duplicated.
Required columns: name, industry, description, target_audience, city, size, offers, looking_for
Optional columns: id, email, phone, website  (multi-values separated by ; or ,)
"""
import csv
import io
import re

from agentTrial import AUDIENCES, BY_ID, COMPANIES, COMPLEMENTARY, NEEDS

REQUIRED = ["name", "industry", "description", "target_audience", "city", "size", "offers", "looking_for"]
ALIASES = {"audience": "target_audience", "target audience": "target_audience", "needs": "looking_for",
           "looking for": "looking_for", "company": "name", "company_name": "name", "url": "website"}
MAX_ROWS = 2000


def _tok(v):
    return [t.strip().lower().replace(" ", "_") for t in re.split(r"[;,]", v or "") if t.strip()]


def parse_csv(raw):
    """raw: bytes or str. Returns {'accepted': [...], 'rejected': [...], 'warnings': [...]} (nothing saved)."""
    text = raw.decode("utf-8-sig", errors="replace") if isinstance(raw, bytes) else raw
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        return {"accepted": [], "rejected": [{"row": 0, "reason": "File is empty"}], "warnings": []}
    cols = {f: ALIASES.get(f.strip().lower(), f.strip().lower()) for f in reader.fieldnames}
    missing = [c for c in REQUIRED if c not in cols.values()]
    if missing:
        return {"accepted": [], "rejected": [{"row": 0, "reason": "Missing columns: " + ", ".join(missing)}],
                "warnings": []}
    accepted, rejected, warnings = [], [], []
    seen = {(c["name"].lower(), c["city"].lower()) for c in COMPANIES}
    used_ids, unknown, n = set(BY_ID), set(), 0
    for i, raw_row in enumerate(reader, start=2):
        if i - 1 > MAX_ROWS:
            warnings.append(f"Only the first {MAX_ROWS} rows were read")
            break
        r = {cols[k]: (v or "").strip() for k, v in raw_row.items() if k in cols}
        if not r.get("name") or not r.get("industry"):
            rejected.append({"row": i, "reason": "name and industry are required"})
            continue
        key = (r["name"].lower(), (r.get("city") or "").lower())
        if key in seen:
            rejected.append({"row": i, "reason": f"duplicate of {r['name']}"})
            continue
        seen.add(key)
        size = r.get("size", "").lower()
        if size not in {"small", "medium", "large"}:
            warnings.append(f"Row {i}: size '{r.get('size', '')}' not recognised, set to small")
            size = "small"
        email = r.get("email", "")
        if email and not re.fullmatch(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", email):
            warnings.append(f"Row {i}: invalid email removed")
            email = ""
        phone = r.get("phone", "")
        if phone and len(re.sub(r"\D", "", phone)) < 7:
            warnings.append(f"Row {i}: invalid phone removed")
            phone = ""
        site = r.get("website", "")
        if site and not site.lower().startswith("http"):
            site = "https://" + site if re.fullmatch(r"[\w.-]+\.[a-z]{2,}(/.*)?", site, re.I) else ""
        aud, offers, looking = (_tok(r.get("target_audience")), _tok(r.get("offers")), _tok(r.get("looking_for")))
        unknown |= {t for t in aud if t not in AUDIENCES} | {t for t in offers + looking if t not in NEEDS}
        industry = r["industry"].lower().replace(" ", "_")
        if industry not in COMPLEMENTARY:
            warnings.append(f"Row {i}: industry '{industry}' has no complement rules, so its industry_fit is 0")
        pid = r.get("id") or ""
        while not pid or pid in used_ids:
            n += 1
            pid = f"U{n:04d}"
        used_ids.add(pid)
        accepted.append({"id": pid, "name": r["name"], "industry": industry, "description": r.get("description", ""),
                         "target_audience": ";".join(aud), "city": r.get("city", "").title(), "size": size,
                         "offers": ";".join(offers), "looking_for": ";".join(looking),
                         "email": email, "phone": phone, "website": site})
    if unknown:
        warnings.append("New vocabulary kept as-is (restart the server so the AI prompts learn it): "
                        + ", ".join(sorted(unknown)[:15]))
    return {"accepted": accepted, "rejected": rejected, "warnings": sorted(set(warnings))[:40]}
