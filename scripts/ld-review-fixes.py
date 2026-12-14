#!/usr/bin/env python3
"""Let's Dance copy fixes (review 2026-12-14). Idempotent. Usage: ldfix.py <public-dir>"""
import pathlib, re, sys
DOMAIN = 'https://letsdanceactivities.org'
PLACEHOLDER = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMSIgaGVpZ2h0PSIxIiB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciPjwvc3ZnPg=='
root = pathlib.Path(sys.argv[1]).resolve()
counts = {}
def bump(k, n=1): counts[k] = counts.get(k, 0) + n
for p in root.rglob('*.html'):
    rel = p.relative_to(root)
    if rel.parts[0] in ('_next', '_ffc-assets'): continue
    s = p.read_text(encoding='utf-8', errors='surrogateescape'); o = s
    depth = len(rel.parts) - 1
    pre = '../' * depth or './'
    # 1. slider backgrounds: root paths inside escaped-quote url() in style attributes
    s2 = re.sub(r"url\(&#039;/(wp-content/[^&]*)&#039;\)", lambda m: "url(&#039;%s%s&#039;)" % (pre, m.group(1)), s)
    if s2 != s: bump('slider'); s = s2
    # Smush lazy iframes (YouTube, Google Calendar): stuck blank on live too -> load directly
    def ifr(m):
        t = m.group(0)
        d = re.search(r'data-src="([^"]+)"', t)
        if not d: return t
        url = d.group(1).replace('https://www.youtube.com/embed/', 'https://www.youtube-nocookie.com/embed/')
        t = re.sub(r'\s*data-src="[^"]+"', '', t)
        t = re.sub(r'src="data:image/svg\+xml;base64,[^"]*"', 'src="%s" loading="lazy"' % url, t)
        t = re.sub(r'\s*data-load-mode="\d"', '', t)
        t = re.sub(r'class="lazyload"\s*', '', t)
        return t
    s2 = re.sub(r'<iframe[^>]*data-src="[^"]+"[^>]*>', ifr, s)
    if s2 != s: bump('iframes'); s = s2
    # commenter avatars: real src instead of the lazy placeholder
    def av(m):
        t = m.group(0)
        d = re.search(r"data-src='([^']+)'", t)
        if not d: return t
        t = re.sub(r"\s*data-srcset='[^']*'", '', t)
        t = re.sub(r"\s*data-src='[^']*'", '', t)
        return t.replace("src='%s'" % PLACEHOLDER, "src='%s' loading='lazy'" % d.group(1))
    s2 = re.sub(r"<img[^>]*class='avatar[^']*'[^>]*>", av, s)
    if s2 != s: bump('avatars'); s = s2
    # header search (no search on a static site)
    s2 = re.sub(r'<button id="search-toggle"[^>]*></button>\s*<div id="search-box" class="clearfix">.*?</div>\s*<!-- end #search-box -->', '', s, flags=re.S)
    if s2 != s: bump('search'); s = s2
    # canonical absolute on the real domain
    page = '/' + '/'.join(rel.parts[:-1]) + ('/' if depth else '')
    if rel.name != 'index.html': page = '/' + str(rel)
    s2 = re.sub(r'<link rel=["\']canonical["\'] href=["\'][^"\']*["\']', '<link rel="canonical" href="%s%s"' % (DOMAIN, page), s)
    if s2 != s: bump('canonical'); s = s2
    if s != o:
        p.write_text(s, encoding='utf-8', errors='surrogateescape'); bump('files')
print(counts)
