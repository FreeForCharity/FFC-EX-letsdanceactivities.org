"""Turn the copied theme's <footer id="colophon" class="site-footer ..."> into a <div>, so the FFC
standard footer is the page's first <footer> (the post-deploy smoke test reads the first one)."""
import pathlib, re, sys
OPEN = re.compile(rb'<footer(\s+id="colophon")?\s+class="site-footer')
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'public')
n = 0
for f in root.rglob('*.html'):
    b = f.read_bytes(); m = OPEN.search(b)
    if not m: continue
    j = b.find(b'</footer>', m.end())
    if j < 0: continue
    b = b[:m.start()] + b'<div' + b[m.start()+len(b'<footer'):j] + b'</div>' + b[j+len(b'</footer>'):]
    f.write_bytes(b); n += 1
print('demoted', n)
