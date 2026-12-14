#!/usr/bin/env python3
"""Repoint two links that are dead on the live WordPress site too.

- 2020-donation-drives/ is a 404 on letsdanceactivities.org; its "send a hug"
  and "Become a Sponsor" links now go to 2020-fundraisers/, which has the
  working PayPal donate button.
- 2020-fundraisers/ has href="contact@letsdanceactivities" (no mailto:), which
  the mirror turned into a missing .html page; it becomes a mailto: link to the
  site's contact address.
Safe to re-run.
"""
import pathlib

ROOT = pathlib.Path("public")
n = 0
for f in ROOT.rglob("*.html"):
    t = f.read_text(encoding="utf-8", errors="surrogateescape")
    new = t.replace("2020-donation-drives/index.html", "2020-fundraisers/index.html")
    new = new.replace('href="contact%40letsdanceactivities.html"', 'href="mailto:letsdanceactivities@gmail.com"')
    if new != t:
        f.write_text(new, encoding="utf-8", errors="surrogateescape")
        n += 1
print(f"[ld-dead-links] fixed {n} pages")
