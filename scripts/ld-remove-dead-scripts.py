"""Remove WordPress scripts that do nothing (or harm) on the static copy.

Script review before cutover (every <script> on the copy, what it did on WP):
- smush-lazy-load(.min).js, smushLazyLoadOptions, hummingbird bundles
  (smush + akismet): images now have real src (unlazy-smush.py); akismet
  only guards WP comment forms, and comments are closed.
- mailchimp-for-wp forms.js + its inline mc4wp helpers: no Mailchimp form is
  left on the copy (newsletter = email request), so they only throw.
- Ninja Forms (book-your-visit-now): its form posted to WP admin-ajax and is
  replaced by the email/phone block; drop its templates, settings,
  underscore/backbone and the noscript notice.
Kept: jQuery, theme menu/slider/quote-slider/wow, comment-reply (harmless),
the FFC footer + cookie scripts, JSON-LD, speculation rules.
Also deletes WP Defender lockout pages that httrack saved as .html files.
"""
import pathlib, re, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'public')
SRC_DEAD = re.compile(r'(smush-lazy-load|mailchimp-for-wp/assets/js/forms|hummingbird-assets/|wp-includes/js/(underscore|backbone)\.min|/js/(underscore|backbone)\.min)')
INLINE_DEAD = re.compile(r'smushLazyLoadOptions|window\.mc4wp|maybePrefixUrlField|nfForms|nfUnderscore|nf-field-\{\{\{|ninja-forms|nfi18n|nfFrontEnd')
SCRIPT = re.compile(r'<script\b([^>]*)>(.*?)</script[^>]*>\s*', re.S | re.I)

def keep(m):
    attrs, body = m.group(1), m.group(2)
    src = re.search(r'\bsrc=["\']([^"\']+)', attrs)
    if src and SRC_DEAD.search(src.group(1)):
        return ''
    if not src and INLINE_DEAD.search(body):
        return ''
    if re.search(r'id=["\'](tmpl-nf-|nf-tmpl-)', attrs):
        return ''
    return m.group(0)

n = 0
for f in root.rglob('*.html'):
    s = f.read_text(encoding='utf-8', errors='surrogateescape')
    if 'wp-defender/assets/css/styles.css' in s and 'locked out' in s.lower():
        f.unlink(); n += 1; continue
    o = SCRIPT.sub(keep, s)
    o = re.sub(r'<noscript class="ninja-forms-noscript-message">.*?</noscript>', '', o, flags=re.S)
    if o != s:
        f.write_text(o, encoding='utf-8', errors='surrogateescape'); n += 1
print('changed', n)
