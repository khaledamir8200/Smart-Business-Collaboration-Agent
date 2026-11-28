"""
Generates a large realistic-looking test dataset of Egyptian companies.
Uses the SAME keyword vocabulary as the agent, so scoring works properly.

Run:  python generate_data.py          (creates 500 companies)
      python generate_data.py 1000     (creates 1000)

Your old companies.csv is backed up to companies_sample.csv (once).
"""
import csv
import os
import random
import shutil
import sys

random.seed(42)  # same data every time -> same demo every time
N = int(sys.argv[1]) if len(sys.argv) > 1 else 500

CITIES = {"Cairo": 40, "Giza": 15, "Alexandria": 15, "Mansoura": 5, "Tanta": 4,
          "Port Said": 4, "Suez": 4, "Hurghada": 4, "Assiut": 3, "Luxor": 3, "Sharm El Sheikh": 3}
SIZES = {"small": 60, "medium": 30, "large": 10}

# industry -> (name suffixes, description templates, offers, looking_for, typical audiences)
INDUSTRIES = {
    "fashion": (["Apparel", "Wear", "Threads", "Atelier", "Studio"],
                ["Streetwear brand", "Modest fashion label", "Casual clothing brand", "Sportswear label"],
                ["apparel", "brand_visibility", "merchandise"],
                ["photography", "social_media", "event_planning", "influencers", "shipping", "printing"],
                ["gen_z", "young_adults", "women", "men"]),
    "food_beverage": (["Cafe", "Kitchen", "Bites", "Roasters", "Foods"],
                      ["Specialty cafe", "Healthy meal prep service", "Bakery and dessert shop", "Catering company"],
                      ["catering", "venues", "brand_visibility"],
                      ["event_planning", "social_media", "shipping", "influencers", "photography"],
                      ["students", "young_adults", "families", "professionals"]),
    "fitness": (["Fit", "Gym", "Athletics", "Active", "Zone"],
                ["Modern gym", "Boutique fitness studio", "CrossFit box", "Yoga and wellness studio"],
                ["venues", "community", "brand_visibility"],
                ["sponsors", "social_media", "apparel", "influencers"],
                ["young_adults", "professionals", "women", "men"]),
    "events": (["Events", "Productions", "Experiences", "Live", "Fest"],
               ["Concert and festival organizer", "Corporate events agency", "Campus events company",
                "Brand activation agency"],
               ["event_planning", "venues", "brand_visibility", "student_reach"],
               ["sponsors", "photography", "catering", "merchandise", "social_media"],
               ["gen_z", "young_adults", "students", "families"]),
    "coworking": (["Hub", "Space", "Works", "Desk", "Nest"],
                  ["Coworking space for freelancers", "Startup hub and incubator", "Creative workspace"],
                  ["venues", "community"],
                  ["event_planning", "catering", "social_media"],
                  ["professionals", "young_adults", "students"]),
    "digital_marketing": (["Digital", "Media", "Growth", "Boost", "Creative"],
                          ["Social media agency", "Performance marketing agency", "Branding and content studio"],
                          ["social_media", "ads", "content_creation", "branding"],
                          ["brand_clients", "photography", "event_planning"],
                          ["gen_z", "young_adults", "women", "professionals"]),
    "photography": (["Lens", "Studio", "Frames", "Visuals", "Pixel"],
                    ["Fashion and product photography studio", "Event photography and video team",
                     "Commercial video production house"],
                    ["photography", "video_production"],
                    ["brand_clients", "social_media"],
                    ["young_adults", "women", "gen_z", "professionals"]),
    "logistics": (["Logistics", "Express", "Shipping", "Cargo", "Delivery"],
                  ["Same-day delivery for online stores", "Nationwide shipping for small businesses",
                   "Fulfillment and warehousing company"],
                  ["shipping", "warehousing", "same_day_delivery"],
                  ["ecommerce_clients", "brand_visibility"],
                  ["families", "professionals", "young_adults"]),
    "influencer_marketing": (["Creators", "Influence", "Collab", "Voices", "Reach"],
                             ["Micro-influencer network", "Lifestyle creator agency", "Creator talent management"],
                             ["influencers", "social_media", "brand_visibility"],
                             ["brand_clients", "photography"],
                             ["gen_z", "women", "young_adults"]),
    "printing": (["Print", "Press", "Pack", "Graphics", "House"],
                 ["Custom printing for merchandise", "Packaging and label printing", "Large-format and signage printing"],
                 ["printing", "packaging", "merchandise"],
                 ["brand_clients", "shipping"],
                 ["professionals", "young_adults"]),
}

PREFIXES = ["Nile", "Delta", "Pyramid", "Cairo", "Sahara", "Horus", "Lotus", "Karnak", "Pharos", "Red Sea",
            "Alex", "Giza", "Sphinx", "Amun", "Zamalek", "Maadi", "Luxor", "Aswan", "Sinai", "Memphis",
            "Orbit", "Spark", "Bloom", "Urban", "Golden", "Falcon", "Oasis", "Cedar", "Pearl", "Nova"]


def pick(weights):
    return random.choices(list(weights), weights=list(weights.values()))[0]


def make_company(i, used):
    industry = random.choice(list(INDUSTRIES))
    suffixes, templates, offers, looking, audiences = INDUSTRIES[industry]
    for _ in range(50):
        name = f"{random.choice(PREFIXES)} {random.choice(suffixes)}"
        if name not in used:
            break
    else:
        name = f"{name} {i}"
    used.add(name)
    city = pick(CITIES)
    return {
        "id": i,
        "name": name,
        "industry": industry,
        "description": f"{random.choice(templates)} based in {city}",
        "target_audience": ";".join(random.sample(audiences, k=random.randint(2, min(3, len(audiences))))),
        "city": city,
        "size": pick(SIZES),
        "offers": ";".join(random.sample(offers, k=random.randint(1, len(offers)))),
        "looking_for": ";".join(random.sample(looking, k=random.randint(2, min(3, len(looking))))),
        "source": "synthetic",
    }


if __name__ == "__main__":
    if os.path.exists("companies.csv") and not os.path.exists("companies_sample.csv"):
        shutil.copy("companies.csv", "companies_sample.csv")
        print("Backed up old file -> companies_sample.csv")
    used = set()
    rows = [make_company(i, used) for i in range(1, N + 1)]
    with open("companies.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Created companies.csv with {len(rows)} companies")