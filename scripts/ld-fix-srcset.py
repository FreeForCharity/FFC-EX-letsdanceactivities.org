#!/usr/bin/env python3
"""Drop srcset / data-srcset values that the mirror mangled.

The httrack mirror cut some srcset lists into one bogus path
(".../name_/letsdanceactivities.org/wp-content/..."), so the browser picked a
missing file and the photo came out blank. A valid list has a width or density
descriptor ("800w", "2x"); a mangled one has none. Dropping the attribute lets
the browser (and Smush lazysizes) fall back to src / data-src, which are intact.
Safe to re-run.
"""
import pathlib
import re

ROOT = pathlib.Path("public")
ATTR = re.compile(r'\s(data-srcset|srcset)="([^"]*)"')
pages = attrs = 0
for f in ROOT.rglob("*.html"):
    t = f.read_text(encoding="utf-8", errors="surrogateescape")

    def fix(m):
        global attrs
        v = m.group(2)
        if re.search(r"\s\d+(\.\d+)?[wx](,|$)", v.strip() + ",") or not v.strip():
            return m.group(0)
        attrs += 1
        return ""

    new = ATTR.sub(fix, t)
    if new != t:
        f.write_text(new, encoding="utf-8", errors="surrogateescape")
        pages += 1
print(f"[ld-fix-srcset] dropped {attrs} mangled srcset attributes on {pages} pages")
