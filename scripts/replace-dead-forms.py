"""Replace dead WP forms with email/phone contact blocks (Clarke 2026-12-14: 'Email and phone links now')."""
import re, sys, pathlib
def balanced(s, start, tag):
    pat = re.compile(r'<(/?)%s\b[^>]*>' % tag, re.I); depth = 0
    for m in pat.finditer(s, start):
        depth += -1 if m.group(1) else 1
        if depth == 0: return m.end()
    return None
def replace_el(s, open_re, tag, new):
    n = 0
    while True:
        m = re.search(open_re, s)
        if not m: return s, n
        e = balanced(s, m.start(), tag)
        if e is None: return s, n
        s = s[:m.start()] + new + s[e:]; n += 1
def block(lines):
    return ('<div class="ffc-contact-instead" style="padding:16px;border:1px solid #ccc;border-radius:6px;margin:12px 0">'
            + ''.join('<p style="margin:6px 0">%s</p>' % l for l in lines) + '</div>')
SITES = {
 'nochaos': {'email': 'adwebb@nochaos.org', 'tel': '+18666626247', 'phone': '866-662-6247', 'rules': [
    (r'<div class="wpforms-container[^"]*" id="wpforms-89">', 'div', 'contact')]},
 'letsdance': {'email': 'letsdanceactivities@gmail.com', 'tel': '+17174210316', 'phone': '717-421-0316', 'rules': [
    (r'<div id="mailchimp-top-bar"', 'div', ''),
    (r'<form id="mc4wp-form-\d+"', 'form', 'news'),
    (r'<div id="nf-form-4-cont"', 'div', 'book')]},
}
def main(root, site):
    c = SITES[site]; mail = '<a href="mailto:%s">%s</a>' % (c['email'], c['email']); tel = '<a href="tel:%s">%s</a>' % (c['tel'], c['phone'])
    texts = {'contact': block(['To contact us, email %s or call %s.' % (mail, tel)]),
             'news': block(['For our newsletter and tour announcements, email %s and ask to be added.' % mail]),
             'book': block(['To book a visit, email %s or call %s.' % (mail, tel), 'Please include your facility name, city and preferred dates.']),
             '': ''}
    stats = {}
    for f in pathlib.Path(root).rglob('*.html'):
        s = f.read_text(encoding='utf-8', errors='surrogateescape'); o = s
        for open_re, tag, kind in c['rules']:
            s, n = replace_el(s, open_re, tag, texts[kind])
            if n: stats[kind or 'removed-topbar'] = stats.get(kind or 'removed-topbar', 0) + 1
        if s != o:
            s = re.sub(r'<script[^>]*id="(?:mailchimp-top-bar-js(?:-extra)?|nf-[^"]*|tmpl-nf-[^"]*)"[^>]*>.*?</script>\s*', '', s, flags=re.S)
            s = re.sub(r'<script[^>]*id="wpforms-[^"]*"[^>]*>.*?</script>\s*', '', s, flags=re.S) if site == 'nochaos' else s
            f.write_text(s, encoding='utf-8', errors='surrogateescape')
    print(stats)
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
