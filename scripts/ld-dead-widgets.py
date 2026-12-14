#!/usr/bin/env python3
"""Remove two kinds of dead links from every mirrored page.

- The Google+ entry in the "Stay connected" widget (Google+ closed in 2019;
  google.com/+letsdanceactivities is a 404).
- Comment "Reply" links. Commenting needs WordPress, so the comment forms were
  already removed; the Reply links pointed at ?replytocom= copies that 404.
Safe to re-run.
"""
import pathlib
import re

GPLUS = re.compile(r'<li class="has-label"><a href="https://google\.com/\+letsdanceactivities"[^>]*>.*?</a></li>', re.S)
REPLY = re.compile(r'<div class="reply"><a rel="nofollow" class="comment-reply-link"[^>]*>.*?</a></div>', re.S)
pages = 0
for f in pathlib.Path("public").rglob("*.html"):
    t = f.read_text(encoding="utf-8", errors="surrogateescape")
    new = REPLY.sub("", GPLUS.sub("", t))
    if new != t:
        f.write_text(new, encoding="utf-8", errors="surrogateescape")
        pages += 1
print(f"[ld-dead-widgets] cleaned {pages} pages")
