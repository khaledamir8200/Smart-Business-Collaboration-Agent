"""Fake-but-obviously-fake contact details for the demo (example.com + 555 numbers)."""
import random
import re
import zlib


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "", name.lower())[:18] or "company"


def fake_contact(name, with_gaps=None):
    """with_gaps: a random.Random -> some companies get NO phone / NO email, so the
    'Not in our data' state is demonstrable. Pass None for complete contacts."""
    s = _slug(name)
    d = {"email": f"hello@{s}.example.com", "phone": f"+20 100 555 {zlib.crc32(s.encode()) % 10000:04d}",
         "website": f"https://{s}.example.com"}
    if with_gaps is not None:
        if with_gaps.random() < 0.3:
            d["phone"] = ""
        if with_gaps.random() < 0.12:
            d["email"] = ""
    return d
