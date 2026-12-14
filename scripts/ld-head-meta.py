#!/usr/bin/env python3
"""Add the head tags the post-deploy smoke check expects to the mirrored pages.

The WordPress mirror in public/ keeps the old site's <head>, which has no CSP,
referrer, theme-color or manifest tags. This adds them right after <head> on
every mirrored page that lacks them. The CSP is deliberately loose
(upgrade-insecure-requests, no plugins) so no embed or script on the copy breaks.
Safe to re-run: pages that already carry the marker are skipped.
"""
import os
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "public")
MARK = "ffc-head-meta"

changed = 0
for path in ROOT.rglob("*.html"):
    text = path.read_text(encoding="utf-8", errors="surrogateescape")
    if MARK in text or "freesia" not in text.lower():
        continue
    i = text.lower().find("<head")
    if i < 0:
        continue
    j = text.find(">", i) + 1
    depth = len(path.relative_to(ROOT).parts) - 1
    prefix = "../" * depth
    tags = (
        f'\n<!-- {MARK} -->'
        '<meta http-equiv="Content-Security-Policy" content="upgrade-insecure-requests; object-src \'none\'">'
        '<meta name="referrer" content="strict-origin-when-cross-origin">'
        '<meta name="theme-color" content="#edde15">'
        f'<link rel="manifest" href="{prefix}manifest.webmanifest">'
    )
    path.write_text(text[:j] + tags + text[j:], encoding="utf-8", errors="surrogateescape")
    changed += 1
print(f"[ld-head-meta] added head tags to {changed} pages")
