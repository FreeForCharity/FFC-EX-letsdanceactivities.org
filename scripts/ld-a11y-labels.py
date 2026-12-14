#!/usr/bin/env python3
"""Give two icon-only controls an accessible name (Lighthouse button-name and
link-name): the phone menu toggle and the floating Call Now button. Nothing
visible changes. Safe to re-run."""
import pathlib

SUBS = [
    ('<button class="menu-toggle" type="button">', '<button class="menu-toggle" type="button" aria-label="Menu">'),
    ('<a href="tel:720-343-7322" id="callnowbutton"', '<a href="tel:720-343-7322" aria-label="Call Let\'s Dance at 720-343-7322" id="callnowbutton"'),
]
pages = 0
for f in pathlib.Path("public").rglob("*.html"):
    t = f.read_text(encoding="utf-8", errors="surrogateescape")
    new = t
    for a, b in SUBS:
        if b not in new:
            new = new.replace(a, b)
    if new != t:
        f.write_text(new, encoding="utf-8", errors="surrogateescape")
        pages += 1
print(f"[ld-a11y-labels] labelled controls on {pages} pages")
