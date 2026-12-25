#!/usr/bin/env python3
"""Keep the phone menu clear and the home slides readable. Idempotent.

Usage: ld-phone-fixes.py <public-dir>

On phones the newsletter bar's arrow sat on top of the menu button, and the
slide text ran straight over the words in the slide pictures.
"""
import pathlib
import re
import sys

CSS = (
    '@media (max-width:767px){'
    '#mailchimp-top-bar .mctb-close{margin-right:64px}'
    '.layer-slider .slider-content{background:rgba(4,22,64,.78);border-radius:8px;'
    'padding:12px 16px;box-sizing:border-box}'
    '}'
)
STYLE = '<style id="ffc-ld-phone">' + CSS + '</style>'

changed = 0
for page in pathlib.Path(sys.argv[1]).resolve().rglob('*.html'):
    text = page.read_text(encoding='utf-8', errors='surrogateescape')
    if 'id="mailchimp-top-bar"' not in text or '</head>' not in text:
        continue
    new = re.sub(r'<style id="ffc-ld-phone">.*?</style>', '', text, flags=re.S)
    new = new.replace('</head>', STYLE + '</head>', 1)
    if new != text:
        page.write_text(new, encoding='utf-8', errors='surrogateescape')
        changed += 1
print(changed, 'pages changed')
