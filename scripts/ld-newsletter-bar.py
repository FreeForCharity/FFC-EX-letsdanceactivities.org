"""Restore the yellow newsletter bar at the top of every cloned page.

The live site shows a Mailchimp Top Bar ("Get on our Newsletter ...") on every
page. Its form posts to WordPress, so replace-dead-forms.py removed it, which
left the copy without the bar. This puts the bar back with the live site's
colours and wording; its button emails the charity instead of posting a form.

Idempotent: pages that already carry the bar are skipped.
Usage: python3 scripts/ld-newsletter-bar.py public
"""
import pathlib
import re
import sys

MARK = 'id="ffc-newsletter-bar"'
EMAIL = 'letsdanceactivities@gmail.com'
BAR = (
    '<div ' + MARK + ' style="background:#edde15;padding:6px 8px;text-align:center;'
    "font-family:'Varela Round',sans-serif;line-height:22px\">"
    '<span style="display:inline-block;color:#222;font-size:15px;padding:5px 8px;margin-right:6px">'
    'Get on our Newsletter &amp; Get Notifications about where we are!</span>'
    '<a href="mailto:' + EMAIL + '?subject=Newsletter%20sign-up" '
    'style="display:inline-block;background:#222;color:#fff;font-size:15px;padding:5px 10px;'
    'border-radius:5px;text-transform:uppercase;text-decoration:none">Subscribe by email</a>'
    '</div>'
)
BODY = re.compile(r'<body\b[^>]*>', re.I)


def main(root):
    changed = 0
    for f in pathlib.Path(root).rglob('*.html'):
        s = f.read_text(encoding='utf-8', errors='surrogateescape')
        if MARK in s or 'freesia' not in s:
            continue
        m = BODY.search(s)
        if not m:
            continue
        s = s[: m.end()] + BAR + s[m.end():]
        f.write_text(s, encoding='utf-8', errors='surrogateescape')
        changed += 1
    print('newsletter bar added to', changed, 'pages')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'public')
