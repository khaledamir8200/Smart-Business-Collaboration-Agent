"""
Adds email / phone / website / source columns to YOUR EXISTING companies.csv.
The values are deliberately fake (example.com, 555 numbers) - real contact data is never invented
by the AI; for the demo these are placeholders. Existing non-empty values are kept.
Usage:  python add_contacts.py        (makes companies_backup.csv first)
"""
import csv
import random
import shutil
from pathlib import Path

from contacts import fake_contact

path = Path(__file__).parent / "companies.csv"
shutil.copy(path, path.with_name("companies_backup.csv"))
with open(path, encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
cols = list(rows[0].keys())
for extra in ("email", "phone", "website", "source"):
    if extra not in cols:
        cols.append(extra)
rnd = random.Random(7)
for r in rows:
    fake = fake_contact(r["name"], with_gaps=rnd)
    for k, v in fake.items():
        r[k] = (r.get(k) or "").strip() or v
    r["source"] = r.get("source") or "sample"
with open(path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
print(f"Updated {len(rows)} companies. Backup: companies_backup.csv")
