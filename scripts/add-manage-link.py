import pathlib, sys, re
repo = sys.argv[1]; root = pathlib.Path(sys.argv[2]); sep = sys.argv[3].encode() if len(sys.argv)>3 else b' | '
href = f'https://github.com/FreeForCharity/{repo}#manage-this-site'
pat = re.compile(rb'(Supported by <a href="https://freeforcharity\.org"([^>]*)>Free For Charity</a>)')
n = 0; skipped = 0
for f in root.rglob('*.html'):
    b = f.read_bytes()
    if b'#manage-this-site' in b: skipped += 1; continue
    m = pat.search(b)
    if not m: continue
    style = m.group(2) or b''
    ins = sep + b'<a href="' + href.encode() + b'"' + style + b'>Manage this site</a>'
    b = b[:m.end()] + ins + b[m.end():]
    f.write_bytes(b); n += 1
print(repo, 'changed', n, 'already', skipped)
