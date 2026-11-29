"""
Creates companies.csv (sample data with CLEARLY FAKE contact details) for the demo.
It will NOT overwrite an existing companies.csv unless you pass --force.
If you already have a companies.csv, run  python add_contacts.py  instead.
Usage:  python make_sample_data.py [--force] [--n 80]
"""
import csv
import random
import sys
from pathlib import Path

from contacts import fake_contact

INDUSTRIES = {
    "fashion": ["Sandstone", "Nile Threads", "Urban Pharaoh", "Delta Denim", "Cairo Cut", "Luxor Looms", "Sahara Style", "Mod Alex"],
    "food_beverage": ["Koshary Lab", "Fresh Press", "Bean Theory", "Zaytoun Kitchen", "Mango Lane", "Falafel Forge", "Oasis Bites", "Brew Mill"],
    "fitness": ["Pulse Gym", "FitNile", "Core Collective", "Iron Oasis", "Run Cairo", "Flex Studio", "Peak Lab", "Move Hub"],
    "events": ["Nile Events", "StudentFirst Hub", "Pop Pharaoh", "Gather Giza", "Stage Craft", "Campus Pulse", "Night Market Co", "Festa Egypt"],
    "coworking": ["Hive Cairo", "Nile Desk", "Orbit Space", "Workwave", "Maadi Loft", "Giza Grid", "Anchor Hub", "Open Door"],
    "digital_marketing": ["BoostUp Digital", "Pixel Pitch", "Reach Lab", "Click Delta", "Brandwave", "Social Sphinx", "Growth Oasis", "AdNile"],
    "photography": ["Pixel Lens Studio", "Frame Fox", "Golden Hour Co", "Shutter Sphinx", "Lookbook Lab", "Snap Delta", "Studio Sable", "Lensmith"],
    "logistics": ["Swift Nile", "Cairo Courier", "Parcel Pharaoh", "LastMile Egypt", "Quick Crate", "Cargo Oasis", "DeliverEase", "Ship Sphinx"],
    "influencer_marketing": ["Influx Creators", "Glow Network", "Viral Delta", "Creator Cairo", "Echo Talent", "Trend Nile", "Clout Co", "Spotlight MENA"],
    "printing": ["PrintWorks Cairo", "Ink Oasis", "Merch Mill", "Stitch & Press", "Giza Graphics", "Pack Pharaoh", "Tee Factory", "Label Lab"],
}
OFFERS = {
    "fashion": ["apparel", "brand_visibility", "merchandise"], "food_beverage": ["catering", "beverages", "brand_visibility"],
    "fitness": ["training", "venues", "brand_visibility"], "events": ["events", "venues", "brand_visibility"],
    "coworking": ["venues", "brand_visibility"], "digital_marketing": ["social_media", "advertising", "digital_marketing"],
    "photography": ["photography", "content_creation", "video_production"], "logistics": ["delivery", "logistics"],
    "influencer_marketing": ["influencer_marketing", "social_media", "brand_visibility"], "printing": ["printing", "merchandise"],
}
LOOKING = {
    "fashion": ["photography", "social_media", "influencer_marketing", "printing"], "food_beverage": ["events", "social_media", "delivery"],
    "fitness": ["events", "influencer_marketing", "apparel"], "events": ["sponsorship", "photography", "printing", "social_media"],
    "coworking": ["events", "social_media"], "digital_marketing": ["clients", "sponsorship", "content_creation"],
    "photography": ["clients", "sponsorship", "brand_visibility"], "logistics": ["clients", "partnerships"],
    "influencer_marketing": ["clients", "sponsorship", "merchandise"], "printing": ["clients", "partnerships"],
}
AUDIENCES = ["gen_z", "young_adults", "students", "professionals", "families", "fitness_enthusiasts", "foodies", "creatives"]
CITIES = ["Cairo", "Cairo", "Cairo", "Giza", "Alexandria", "Giza"]
FIELDS = ["id", "name", "industry", "description", "target_audience", "city", "size",
          "offers", "looking_for", "email", "phone", "website", "source"]


def build(n, seed=7):
    rnd = random.Random(seed)
    rows, i = [], 1
    for ind, names in INDUSTRIES.items():
        for name in names:
            if i > n:
                break
            aud = rnd.sample(AUDIENCES, rnd.choice([2, 3]))
            offers = rnd.sample(OFFERS[ind], min(2, len(OFFERS[ind])))
            looking = rnd.sample(LOOKING[ind], 2)
            row = {"id": f"C{i:03d}", "name": name, "industry": ind,
                   "description": f"{name} is a {rnd.choice(['small', 'growing'])} {ind.replace('_', ' ')} business serving {aud[0].replace('_', ' ')}.",
                   "target_audience": ";".join(aud), "city": rnd.choice(CITIES),
                   "size": rnd.choice(["small", "small", "medium", "large"]),
                   "offers": ";".join(offers), "looking_for": ";".join(looking), "source": "sample"}
            row.update(fake_contact(name, with_gaps=rnd))
            rows.append(row)
            i += 1
    return rows


if __name__ == "__main__":
    out = Path(__file__).parent / "companies.csv"
    if out.exists() and "--force" not in sys.argv:
        sys.exit("companies.csv already exists. Use --force to overwrite, or run add_contacts.py.")
    n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 80
    rows = build(n)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} companies to {out}")
