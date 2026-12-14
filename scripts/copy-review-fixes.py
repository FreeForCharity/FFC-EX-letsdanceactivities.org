#!/usr/bin/env python3
"""Mechanical fixes for 702 static copies, from the side-by-side reviews.

Usage: copyfix.py <public-dir>
- remove WordPress comment forms (div#respond) that post to wp-comments-post.php
- remove the copied Cloudflare Web Analytics beacon
- remove the wp-emoji settings + loader scripts (they fetch a missing file)
- make root-absolute /wp-content and /wp-includes paths inside inline scripts page-relative
- keep the FFC cookie notice buttons readable when a theme forces button styles
Idempotent.
"""
import pathlib
import re
import sys

COOKIE_CSS = (
    '<style id="ffc-cookie-button-fix">'
    '#ffc-cookie-notice button[data-ffc-consent="accept"]{background:#333!important;color:#fff!important;border:0!important}'
    '#ffc-cookie-notice button[data-ffc-consent="decline"]{background:transparent!important;color:inherit!important;border:1px solid currentColor!important}'
    '</style>'
)


def remove_div_by_id(s, div_id):
    m = re.search(r'<div\b[^>]*\bid="%s"[^>]*>' % re.escape(div_id), s)
    if not m:
        return s, False
    depth, pos = 1, m.end()
    tag = re.compile(r'<(/?)div\b[^>]*>', re.I)
    while depth:
        t = tag.search(s, pos)
        if not t:
            return s, False
        depth += -1 if t.group(1) else 1
        pos = t.end()
    return s[: m.start()] + s[pos:], True


def fix(path, root):
    s = path.read_text(encoding='utf-8', errors='surrogateescape')
    o = s
    stats = []
    if 'wp-comments-post' in s:
        s, ok = remove_div_by_id(s, 'respond')
        if ok:
            stats.append('comment-form')
    n = len(s)
    s = re.sub(r'<script[^>]*static\.cloudflareinsights\.com/beacon[^>]*>\s*</script>\s*', '', s)
    if len(s) != n:
        stats.append('beacon')
    n = len(s)
    s = re.sub(r'<script id="wp-emoji-settings"[^>]*>.*?</script>\s*', '', s, flags=re.S)
    s = re.sub(r'<script type="module">\s*/\*! This file is auto-generated \*/\s*var e="script#wp-emoji-settings".*?</script>\s*', '', s, flags=re.S)
    if len(s) != n:
        stats.append('emoji')
    rel = path.relative_to(root)
    depth = len(rel.parts) - 1
    pre = './' if depth == 0 else '../' * depth

    def inline(m):
        body = re.sub(r"""(['"])/(wp-content|wp-includes)/""", lambda k: k.group(1) + pre + k.group(2) + '/', m.group(2))
        return m.group(1) + body + m.group(3)

    s2 = re.sub(r'(<script(?![^>]*\bsrc=)(?![^>]*type="(?:speculationrules|application/(?:ld\+)?json)")[^>]*>)(.*?)(</script>)', inline, s, flags=re.S)
    if s2 != s:
        stats.append('inline-paths')
    s = s2
    if 'id="ffc-cookie-notice"' in s and 'ffc-cookie-button-fix' not in s and '</head>' in s:
        s = s.replace('</head>', COOKIE_CSS + '</head>', 1)
        stats.append('cookie-css')
    if s != o:
        path.write_text(s, encoding='utf-8', errors='surrogateescape')
    return stats


def main():
    root = pathlib.Path(sys.argv[1])
    totals = {}
    for f in root.rglob('*.html'):
        if f.relative_to(root).parts[0] in ('_next', '_ffc-assets'):
            continue
        for k in fix(f, root):
            totals[k] = totals.get(k, 0) + 1
    print(' '.join(f'{k}={v}' for k, v in sorted(totals.items())) or 'no changes')


if __name__ == '__main__':
    main()
