"""Build copy listing pages page/N from live HTML: copy's page-1 shell + live <main>."""
import re, sys, os, pathlib, html
from urllib.parse import urlsplit, unquote

def rel_prefix(depth): return '../' * depth

SKIP = re.compile(r'^(?:[a-z][a-z0-9+.-]*:|//|#|/|\?)', re.I)

def shift_relative(doc, extra):
    """Prepend `extra` to relative URLs in attributes and url()."""
    def fix(u):
        if not u or SKIP.match(u): return u
        return extra + u
    doc = re.sub(r'(\s(?:href|src|action|data-src|poster)=)(["\'])(.*?)\2',
                 lambda m: m.group(1)+m.group(2)+fix(m.group(3))+m.group(2), doc)
    doc = re.sub(r'(\ssrcset=)(["\'])(.*?)\2',
                 lambda m: m.group(1)+m.group(2)+', '.join(
                     ' '.join([fix(p.strip().split(' ')[0])]+p.strip().split(' ')[1:]) for p in m.group(3).split(', ') if p.strip())+m.group(2), doc)
    doc = re.sub(r'url\((["\']?|&#039;|&apos;)([^)"\']*?)\1\)', lambda m: 'url(%s%s%s)'%(m.group(1),fix(m.group(2)),m.group(1)), doc)
    return doc

def localize(doc, host, prefix, missing, root):
    pat = re.compile(r'(?:https?:)?//(?:www\.)?'+re.escape(host)+r'(/[^"\'\s<>),]*)?')
    def sub(m):
        path = m.group(1) or '/'
        path = path.split('#')[0]
        if '?' in path: return m.group(0)
        p = unquote(path).lstrip('/')
        if p == '' or p.endswith('/'): p += 'index.html'
        if p.startswith('wp-content/') and not (root/p).exists(): missing.add('https://'+host+'/'+p)
        return prefix + p
    return pat.sub(sub, doc)

def main(copy_root, fetched_root, host):
    root = pathlib.Path(copy_root); fr = pathlib.Path(fetched_root)/host
    missing=set(); made=[]
    for live in sorted(fr.rglob('page/*/index.html')):
        rel = live.relative_to(fr)                # X/page/N/index.html
        parts = rel.parts
        base = pathlib.Path(*parts[:-3])          # X
        shell_path = root/base/'index.html'
        if not shell_path.exists(): print('no shell for', rel); continue
        shell = shell_path.read_text(encoding='utf-8', errors='replace')
        lv = live.read_text(encoding='utf-8', errors='replace')
        lm = re.search(r'<main id="main".*?</main>', lv, re.S)
        sm = re.search(r'<main id="main".*?</main>', shell, re.S)
        if not lm or not sm: print('no main', rel); continue
        depth = len(rel.parts)-1
        newmain = localize(lm.group(0), host, rel_prefix(depth), missing, root)
        out = shift_relative(shell[:sm.start()], '../../') + newmain + shift_relative(shell[sm.end():], '../../')
        t = re.search(r'<title>.*?</title>', lv, re.S)
        if t: out = re.sub(r'<title>.*?</title>', lambda _: t.group(0), out, count=1, flags=re.S)
        c = re.search(r'<link rel=["\']canonical["\'][^>]*>', lv)
        out = re.sub(r'<link rel=["\']canonical["\'][^>]*>', lambda _: c.group(0) if c else '', out, count=1)
        dst = root/rel; dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(out, encoding='utf-8'); made.append(str(rel))
    print('made', len(made)); open('/tmp/missing-%s.txt'%host,'w').write('\n'.join(sorted(missing))+'\n')
    print('missing assets', len(missing))

if __name__ == '__main__': main(*sys.argv[1:4])
