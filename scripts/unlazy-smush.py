"""Replace WP Smush lazy-loading with real image sources.

The copied pages keep Smush's placeholders (a 1x1 SVG in src, the real file in
data-src, slider backgrounds in data-bg-image). Until smush-lazy-load.js runs,
the header image is an empty ~890px box, so the homepage shows a large white
gap while scrolling. This writes the real URLs into src/srcset/style and uses
native loading="lazy" instead (the header and logo load eagerly).
"""
import html, pathlib, re, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'public')
IMG = re.compile(r'<img\b[^>]*\bdata-src="[^"]*"[^>]*>', re.S)
BG = re.compile(r'<(div|section|a|span)\b([^>]*\bclass="[^"]*\blazyload\b[^"]*"[^>]*\bdata-bg-image="([^"]*)"[^>]*)>', re.S)

def attr(tag, name):
    m = re.search(r'\s' + name + r'="([^"]*)"', tag)
    return m.group(1) if m else None

def drop(tag, name):
    return re.sub(r'\s' + name + r'="[^"]*"', '', tag)

def fix_class(tag):
    return re.sub(r'class="([^"]*)"', lambda m: 'class="%s"' % re.sub(r'\s*\blazyload\b', '', m.group(1)).strip(), tag, count=1)

def fix_img(m):
    t = m.group(0)
    real = attr(t, 'data-src')
    t = drop(t, 'src')
    t = t.replace('data-src="', 'src="', 1)
    if attr(t, 'data-srcset') is not None:
        t = drop(t, 'srcset').replace('data-srcset="', 'srcset="', 1)
    if attr(t, 'data-sizes') is not None:
        t = drop(t, 'sizes').replace('data-sizes="', 'sizes="', 1)
    t = re.sub(r'\sstyle="--smush-placeholder[^"]*"', '', t)
    t = fix_class(t)
    cls = attr(t, 'class') or ''
    if 'loading=' not in t:
        eager = 'header-image' in cls or 'logo' in (real or '')
        t = t[:4] + (' fetchpriority="high"' if 'header-image' in cls else (' loading="lazy"' if not eager else '')) + t[4:]
    return t

def fix_bg(m):
    t = m.group(0)
    url = html.unescape(m.group(3))
    t = re.sub(r'\sstyle="background-image:inherit"', '', t)
    t = re.sub(r'\sdata-bg-image="[^"]*"', ' style="background-image:%s"' % html.escape(url, quote=True), t)
    return fix_class(t)

ANYIMG = re.compile(r"<img\b[^>]*\bclass=(['\"])[^'\"]*\blazyload\b[^>]*>", re.S)

def strip_any(m):
    return re.sub(r"(class=['\"][^'\"]*?)\s*\blazyload\b", r"\1", m.group(0), count=1)

n = 0
for f in root.rglob('*.html'):
    s = f.read_text(encoding='utf-8', errors='surrogateescape')
    o = ANYIMG.sub(strip_any, BG.sub(fix_bg, IMG.sub(fix_img, s)))
    if o != s:
        f.write_text(o, encoding='utf-8', errors='surrogateescape'); n += 1
print('unlazied', n)
