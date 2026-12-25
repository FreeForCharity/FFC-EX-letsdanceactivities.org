#!/usr/bin/env python3
"""Fix what the page-by-page look at the live site found. Idempotent.

Usage: ld-live-review.py <public-dir>
"""
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(sys.argv[1]).resolve()
OLD = 'https://letsdanceactivities.files.wordpress.com/'
CSS = (
    'iframe[src*="youtube"]{aspect-ratio:16/9;height:auto;max-width:100%}'
    'iframe[src*="youtube"][height="593"]{aspect-ratio:4/3}'
    '.entry-content .has-huge-font-size,.entry-content p[style*="font-size"]{line-height:1.35}'
    '@media (max-width:1100px){.layer-slider .slider-content{background:rgba(4,22,64,.78);'
    'border-radius:8px;padding:12px 16px;box-sizing:border-box}}'
    '@media (min-width:768px) and (max-width:1100px){'
    '#mailchimp-top-bar.mctb-medium .mctb-close{padding-top:0;padding-bottom:0}}'
    # A scrollbar in the menu's + buttons took the click in narrow windows.
    '.sub-menu-toggle{overflow:hidden;padding:0}'
    # The green call button is fixed to the bottom of a phone screen.
    '@media (max-width:650px){#ffc-standard-footer{padding-bottom:84px!important}}'
)
STYLE = '<style id="ffc-ld-live">' + CSS + '</style>'
SHARE = {
    'uploads/2017/04/about-us-1.jpg': 'uploads/2019/11/4.png',
    'uploads/2018/01/BHP.Youtube.Art_.png': 'uploads/2018/01/BHP.Youtube.Art_-1024x576.png',
    'uploads/2018/01/IMG_5346.jpg': 'uploads/2018/01/IMG_5346-400x300.jpg',
    'uploads/2018/01/download.jpeg': 'uploads/2018/01/download.jpg',
    'uploads/2024/07/James-Strong.png': 'uploads/2024/07/James-Strong-797x1024.png',
}
CREDIT = re.compile(
    r'[ \t]*<!--(?:(?!-->).)*(?:wpmudev\.com|wordpress\.org/plugins|callnowbutton\.com'
    r'|/ Mailchimp|Mirrored from|HTTrack)(?:(?!-->).)*-->\n?', re.S | re.I)


def picture(name, prefix, width, height, alt):
    return (f'<img loading="lazy" decoding="async" src="{prefix}wp-content/uploads/{name}" '
            f'alt="{alt}" width="{width}" height="{height}" class="alignnone size-full" />')


def pager(page, text):
    """The capture pointed every "Previous Page" at page 2 and lost "Next"."""
    number = int(page.parent.name) if page.parent.parent.name == 'page' else 1
    base = page.parent.parent.parent if number > 1 else page.parent

    def link(target, label):
        where = base if target == 1 else base / 'page' / str(target)
        if target < 1 or not (where / 'index.html').exists():
            return ' '
        href = os.path.relpath(where / 'index.html', page.parent).replace(os.sep, '/')
        return f' <a href="{href}">{label}</a> '

    # Single posts use the same list for their neighbours; leave those alone.
    return re.sub(
        r'<ul class="default-wp-page clearfix">(?:(?!</ul>).)*?(?:Previous|Next) Page(?:(?!</ul>).)*</ul>',
        '<ul class="default-wp-page clearfix"> <li class="previous">'
        + link(number + 1, '&laquo; Previous Page') + '</li> <li class="next">'
        + link(number - 1, 'Next Page &raquo;') + '</li> </ul>',
        text, flags=re.S)


changed = 0
for page in ROOT.rglob('*.html'):
    text = page.read_text(encoding='utf-8', errors='surrogateescape')
    rel = page.relative_to(ROOT).as_posix()
    prefix = '../' * rel.count('/')
    new = CREDIT.sub('', text)
    if '</head>' in new and 'id="masthead"' in new:
        new = re.sub(r'<style id="ffc-ld-live">.*?</style>', '', new, flags=re.S)
        new = new.replace('</head>', STYLE + '</head>', 1)
    new = pager(page, new)
    # The site no longer runs on WordPress.
    new = re.sub(r'\s*\|\s*Powered by:\s*<a title="WordPress"[^>]*>WordPress</a>', '', new)
    new = new.replace('>../../../book-your-visit-now/index.html</a>',
                      '>letsdanceactivities.org/book-your-visit-now</a>')

    new = new.replace('get notifications.\\</p>', 'get notifications.</p>')

    # Share pictures whose full-size file was never copied.
    for gone, kept in SHARE.items():
        if gone in new:
            new = new.replace(gone, kept)
            new = re.sub(r'<meta property="og:image:(?:width|height)"[^>]*>\n?', '', new)

    # Pictures that were still served by the charity's old wordpress.com site.
    new = new.replace(OLD + '2014/08/unnamed.jpg?w=300',
                      prefix + 'wp-content/uploads/2014/08/unnamed-300x225.jpg')
    new = new.replace(OLD + '2014/08/unnamed.jpg', prefix + 'wp-content/uploads/2014/08/unnamed.jpg')
    hollis = 'wp-content/uploads/2014/08/hollis-bouldercreek.jpg'
    new = new.replace('content="' + OLD + '2014/08/hollis-bouldercreek.jpg',
                      'content="https://letsdanceactivities.org/' + hollis)
    new = new.replace(OLD + '2014/08/hollis-bouldercreek.jpg', prefix + hollis)
    new = re.sub(r'https://eep\.io/mc-gallery/[^"]*?a5ec89a0[^"]*\.png" alt=""',
                 prefix + 'wp-content/uploads/2019/08/colorado-2019.png" alt="Let&#8217;s Dance Activities, '
                 'a music and movement program with a special touch"', new)
    if rel == 'happy-holidays-2017/index.html':
        new = re.sub(
            r'<p>&lt;img src=.*?/&gt;</p>',
            lambda _: '<p>' + picture('2017/12/lets-dance-tour-dates.png', prefix, 800, 800,
                                      'Let&#8217;s Dance Tour Dates')
            + f'</p>\n<p><a href="{prefix}book-your-visit-now/index.html">'
            + picture('2017/04/click-here-to-book-now.png', prefix, 800, 800, 'Click here to book now')
            + '</a></p>', new, flags=re.S)
    if rel == 'blog/portfolio/index.html':
        # Arrows of a slideshow whose script is gone; they filled the screen.
        new = re.sub(r'(?:<br />\s*)?<a href="#" aria-label="(?:previous|next)" aria-role="button">'
                     r'<svg.*?</svg>(?:<br />\s*)?</a>', '', new, flags=re.S)
    if new != text:
        page.write_text(new, encoding='utf-8', errors='surrogateescape')
        changed += 1
print(changed, 'pages changed')
