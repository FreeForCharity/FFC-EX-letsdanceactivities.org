#!/usr/bin/env python3
"""Put back the parts of the WordPress site that needed its server.

- the yellow newsletter bar with its email box (Mailchimp Top Bar)
- the newsletter form in the sidebar and on the sign-up page
- the booking form
- the header search box, its results page and its list of pages
- share pictures and addresses that start with https://

The forms send through the visitor's own email app (public/ffc-mail-forms.js).
The search reads public/ffc-search-index.json, which this script writes, so run
it again after adding or changing a page.

Idempotent. Usage: python3 scripts/ld-restore-wp-features.py
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path('public')
SITE = 'https://letsdanceactivities.org'
EMAIL = 'letsdanceactivities@gmail.com'

BAR = f'''<div id="mailchimp-top-bar" class="mctb mctb-sticky mctb-position-top mctb-medium">
<div class="mctb-bar">
<form method="post" action="mailto:{EMAIL}" enctype="text/plain" data-ffc-to="{EMAIL}" data-ffc-subject="Newsletter sign-up" data-ffc-thing="sign-up">
<label class="mctb-label" for="mailchimp-top-bar__email">Get on our Newsletter &amp; Get Notifications about where we are!</label>
<input type="email" name="email" placeholder="Your email address.." class="mctb-email" required id="mailchimp-top-bar__email" autocomplete="email" data-ffc-label="Please add this address to the newsletter">
<input type="submit" value="Subscribe" class="mctb-button">
<input type="hidden" name="_mctb_no_js" value="1">
</form>
</div>
</div>
<script>var mctb = {{"cookieLength":"365","icons":{{"hide":"&#x25B2;","show":"&#x25BC;"}},"position":"top","state":{{"submitted":false,"success":false}}}};</script>
<script defer src="%UP%wp-content/plugins/mailchimp-top-bar/assets/script725d.js?ver=1.7.8"></script>
'''

FORMS_JS = '<script defer src="%UP%ffc-mail-forms.js"></script>'
SEARCH_JS = '<script defer src="%UP%ffc-site-search.js"></script>'

SEARCH = '''<button id="search-toggle" class="header-search" type="button" aria-label="Search"></button>
							<div id="search-box" class="clearfix">
								<form class="search-form" action="%UP%search/index.html" method="get" role="search">
		<input type="search" name="s" class="search-field" placeholder="Search ..." autocomplete="off" aria-label="Search">
	<button type="submit" class="search-submit" aria-label="Search"><i class="search-icon"></i></button>
	</form> <!-- end .search-form -->							</div>  <!-- end #search-box -->
'''


def newsletter(number):
    def field(label, name, extra='type="text"'):
        fid = f'mc4wp-{number}-{name}'
        return (f'<p>\n    <label for="{fid}">{label}</label>\n    <input {extra} '
                f'name="{name}" id="{fid}" data-ffc-label="{label.rstrip(": ")}">\n</p>\n')
    return (f'<form id="mc4wp-form-{number}" class="mc4wp-form mc4wp-form-450 mc4wp-form-theme mc4wp-form-theme-blue" '
            f'method="post" action="mailto:{EMAIL}" enctype="text/plain" data-ffc-to="{EMAIL}" '
            'data-ffc-subject="Newsletter sign-up" data-ffc-thing="sign-up"><div class="mc4wp-form-fields">'
            + field('First Name', 'FNAME') + field('Last Name', 'LNAME') + field('Facility', 'MMERGE3')
            + field('Email address: ', 'EMAIL', 'type="email" placeholder="Your email address" required')
            + '\n<p>\n	<input type="submit" value="Subscribe" />\n</p></div></form>')


BOOKING_FIELDS = [
    ('First Name', 'text', True, 'half', 'given-name'),
    ('Last Name', 'text', True, 'half', 'family-name'),
    ('Facility or Community Name', 'text', True, 'half alone', 'organization'),
    ('Email', 'email', True, 'half', 'email'),
    ('Phone', 'tel', True, 'half', 'tel'),
    ('Address', 'text', False, '', 'street-address'),
    None,
    ('#1 Date Preferred', 'date', True, '', ''),
    ('#1 Preferred Time', 'text', True, '', ''),
    ('#2 Date Preferred', 'date', True, '', ''),
    ('#2 Preferred Time', 'text', True, '', ''),
    ('How Much Can your Community Afford?', 'text', True, '', ''),
    ('Tell us about your community and program preferences', 'textarea', True, '', ''),
]

# Old addresses the site still links to; WordPress guessed the page from them.
OLD_LINKS = {
    'http://letsdanceactivities.com/lets-dance-program/storytelling/': 'blog/handpan-storytelling/index.html',
    'http://letsdanceactivities.com/hang-panart-instrument/': 'instrument/index.html',
    'http://letsdanceactivities.com/about-hollis-taylor/': 'hollis/index.html',
}

BOOKING_CSS = '''<style id="ffc-booking-css">
#ffc-booking{display:flex;flex-wrap:wrap;column-gap:2.5%;margin:0 0 30px}
#ffc-booking>*{flex:0 0 100%;box-sizing:border-box}
#ffc-booking hr{height:1px;margin:0 0 25px;border:0;background:#ddd}
#ffc-booking .ffc-req{color:#e80000}
#ffc-booking .ffc-field{margin:0 0 25px}
#ffc-booking .ffc-field label{display:block;margin:0 0 10px;font-weight:700}
#ffc-booking .ffc-field input,#ffc-booking .ffc-field textarea{box-sizing:border-box;width:100%;margin:0;padding:11px;border:1px solid #ddd;border-radius:4px;background:#f9f9f9;font:inherit;color:inherit}
#ffc-booking .ffc-field input{height:44px}
#ffc-booking .ffc-field textarea{height:200px}
@media (min-width:601px){#ffc-booking .half{flex-basis:48.75%}#ffc-booking .alone{margin-right:48.75%}}
</style>'''


def booking():
    out = [BOOKING_CSS, '<h3>Request a visit for YOUR community NOW!</h3>',
           f'<form id="ffc-booking" method="post" action="mailto:{EMAIL}" enctype="text/plain" data-ffc-to="{EMAIL}" '
           'data-ffc-subject="Visit request" data-ffc-thing="request">',
           '<div>Fields marked with an <span class="ffc-req">*</span> are required</div>', '<hr>',
           '<div><p>We are excited and honored to offer this special program all over the state of Colorado. This program '
           'inspires so many of us and we want to add YOUR community to our schedule.</p>'
           '<p>Hopefully, you looked at your schedule above and found a time we are visiting your area. Then choose the dates '
           'that we have openings, we need travel time between places, usually, we do mornings, afternoons, evenings as well as '
           'weekends.</p><p>Please request 2 dates for your community and within 48 hours we will respond with a W9, invoice, '
           'vaccination records, and confirmation with set-up instructions.</p></div>', '<hr>']
    for n, f in enumerate(BOOKING_FIELDS):
        if f is None:
            out.append('<hr>')
            continue
        label, kind, required, css, auto = f
        star = ' <span class="ffc-req">*</span>' if required else ''
        attrs = f'id="ffc-booking-{n}" name="{label}" data-ffc-label="{label}"' + (' required' if required else '')
        attrs += f' autocomplete="{auto}"' if auto else ''
        box = f'<textarea {attrs}></textarea>' if kind == 'textarea' else f'<input type="{kind}" {attrs}>'
        cls = ('ffc-field ' + css).strip()
        out.append(f'<div class="{cls}"><label for="ffc-booking-{n}">{label}{star}</label>{box}</div>')
    out += ['<div><input type="submit" value="Book Your Visit NOW!"></div>', '</form>']
    return '\n'.join(out)


def balanced(s, start, tag='div'):
    depth = 0
    for m in re.finditer(r'<(/?)%s\b[^>]*>' % tag, s[start:], re.I):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return start + m.end()
    raise ValueError('unbalanced ' + tag)


def cut(s, opening):
    i = s.find(opening)
    return (s, -1) if i < 0 else (s[:i] + s[balanced(s, i):], i)


def restore(s, up):
    s, _ = cut(s, '<div id="ffc-newsletter-bar"')
    box = '<div class="ffc-contact-instead"'
    if 'To book a visit, email' in s:
        i = s.find(box)
        tail = balanced(s, i)
        # The live page nests the form in <p><code>, which would set it in the code font.
        rest = re.sub(r'^\s*(<!-- That data is.*?-->)?\s*</code></p>', '', s[tail:], count=1, flags=re.S)
        s = s[:i] + '</code></p>\n' + booking() + rest
    number = 1
    while True:
        s, i = cut(s, box)
        if i < 0:
            break
        s = s[:i] + newsletter(number) + s[i:]
        number += 1
    if 'id="search-toggle"' not in s:
        s = re.sub(r'(<!-- end \.header-info -->)\s*', lambda m: m.group(1) + '\n' + SEARCH.replace('%UP%', up), s, count=1)
    if 'id="mailchimp-top-bar"' not in s:
        s = s.replace('<footer id="ffc-standard-footer"', BAR.replace('%UP%', up) + '<footer id="ffc-standard-footer"', 1)
    if 'ffc-mail-forms.js' not in s:
        s = s.replace('</body>', FORMS_JS.replace('%UP%', up) + '</body>', 1)

    def absolute(m):
        value = m.group(3)
        if re.match(r'[a-z]+:', value, re.I):
            return m.group(0)
        if value.startswith('/'):
            return m.group(1) + SITE + value + '"'
        return m.group(1) + SITE + '/' + re.sub(r'^(\.\./|\./)+', '', value) + '"'
    s = re.sub(r'(<meta (property|name)="(?:og:url|og:image|og:image:secure_url|og:image:url|twitter:image)" content=")([^"]+)"',
               absolute, s)

    def ld_json(m):
        body = re.sub(r'"\\?/(?!/)', lambda _: '"' + SITE.replace('/', '\\/') + '\\/', m.group(2))
        return m.group(1) + body.replace('\\/search\\/{search_term_string}\\/', '\\/?s={search_term_string}') + m.group(3)
    s = re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)', ld_json, s, flags=re.S)
    for old, new in OLD_LINKS.items():
        s = s.replace('href="' + old + '"', 'href="' + up + new + '"')
    s = s.replace('book-your-visit-now/https_/letsdanceactivities.org/book-your-visit-now/', 'book-your-visit-now/')
    return s.replace('http://letsdanceactivities.files.wordpress.com', 'https://letsdanceactivities.files.wordpress.com')


def plain(fragment):
    fragment = re.sub(r'<(script|style|form)\b.*?</\1>', ' ', fragment, flags=re.S | re.I)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', fragment))).strip()


def between(s, start, end):
    i = s.find(start)
    j = s.find(end, i)
    return s[i:j] if i >= 0 and j >= 0 else ''


def entry(s, path):
    """One line of the search list, or None for lists and pages the search never showed."""
    body = re.search(r'<body[^>]*class="([^"]*)"', s)
    ident = body and re.search(r'\b(postid|page-id)-(\d+)', body.group(1))
    if not ident or '/page/' in path or path.endswith(('/embed/', '/feed/')):
        return None
    post = ident.group(1) == 'postid'
    title = re.search(r'<h1 class="page-title">(.*?)</h1>', s, re.S) or re.search(r'<title>(.*?)(?: \| .*?)?</title>', s, re.S)
    content = re.search(r'<div class="entry-content[^>]*>', s)
    text = ''
    if content:
        end = s.find('<!-- entry-content clearfix-->', content.end())
        end = end if end > 0 else s.find('<!-- end .entry-content', content.end())
        end = end if end > 0 else balanced(s, content.start())
        text = plain(s[content.end():end])
    elif path == '':
        text = plain(between(s, '<div id="content">', '<aside id="secondary">'))
    item = {'id': int(ident.group(2)), 'url': path, 'title': plain(title.group(1)), 'text': text}
    if post:
        date = re.search(r'Date  :<a[^>]*>\s*(.*?)\s*</a>', s, re.S)
        cats = re.findall(r'<a href="(?:\.\./)+(category/[^"]+)index\.html" rel="category tag">(.*?)</a>', s)
        item['date'] = plain(date.group(1)) if date else ''
        item['cats'] = [[u, plain(c)] for u, c in dict(cats).items()] if cats else []
    figure = re.search(r'<figure class="post-featured-image">.*?<img[^>]*src="(?:\.\./)*([^"]+)"', s, re.S)
    if figure:
        item['img'] = figure.group(1)
    return item


def search_page():
    """The results page: a category page with an empty list."""
    s = (ROOT / 'category/monthly-newsletter/index.html').read_text(encoding='utf-8', errors='surrogateescape')
    s = s.replace('../../', '../')
    s = re.sub(r'(<body class=")[^"]*', r'\1search search-results custom-background wp-embed-responsive '
               'wp-theme-freesia-empire left-sidebar-layout blog-large ', s, count=1)
    i = s.index('<main id="main"')
    s = s[:i] + '<main id="main" class="site-main clearfix"></main>' + s[balanced(s, i, 'main'):]
    s = re.sub(r'<ul class="default-wp-page clearfix">.*?</ul>', '', s, count=1, flags=re.S)
    s = re.sub(r'<h1 class="page-title">.*?</h1>', '<h1 class="page-title">Search Results</h1>', s, count=1, flags=re.S)
    s = re.sub(r"<title>.*?</title>", "<title>Search Results | Let&#039;s Dance</title>", s, count=1, flags=re.S)
    s = re.sub(r'<link rel="canonical"[^>]*>', '<meta name="robots" content="noindex, follow" />', s, count=1)
    s = re.sub(r'<link rel="(?:alternate|next|prev)"[^>]*>\s*', '', s)
    s = re.sub(r'<meta (?:property="og:|name="twitter:|name="description)[^>]*>\s*', '', s)
    s = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', '', s, flags=re.S)
    s = re.sub(r' (?:current-menu-item|current-menu-parent|current-menu-ancestor|current_page_item)', '', s)
    s = s.replace('<form class="search-form" action="../search/index.html"', '<form class="search-form" action="index.html"')
    s = s.replace('</body>', SEARCH_JS.replace('%UP%', '../') + '</body>', 1)
    (ROOT / 'search').mkdir(exist_ok=True)
    (ROOT / 'search/index.html').write_text(s, encoding='utf-8', errors='surrogateescape', newline='')


def main():
    pages, index = 0, []
    for f in sorted(ROOT.rglob('*.html')):
        rel = f.relative_to(ROOT)
        if rel.parts[0] in ('search', 'wp-content'):
            continue
        s = f.read_bytes().decode('utf-8', 'surrogateescape')
        if 'freesia' not in s:
            continue
        up = '../' * (len(rel.parts) - 1)
        path = rel.as_posix()[:-len('index.html')]
        new = restore(s, up)
        if rel.as_posix() == 'index.html' and 'ffc-site-search.js' not in new:
            new = new.replace('</body>', SEARCH_JS.replace('%UP%', '') + '</body>', 1)
        if new != s:
            f.write_bytes(new.encode('utf-8', 'surrogateescape'))
            pages += 1
        if rel.name == 'index.html':
            item = entry(new, path)
            if item:
                index.append(item)
    search_page()
    lines = ',\n'.join(json.dumps(i, ensure_ascii=False) for i in index)
    (ROOT / 'ffc-search-index.json').write_text('[\n' + lines + '\n]\n', encoding='utf-8', errors='replace')
    print(f'{pages} pages changed, {len(index)} pages in the search list')


if __name__ == '__main__':
    main()
