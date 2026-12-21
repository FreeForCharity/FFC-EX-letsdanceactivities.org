#!/usr/bin/env python3
"""Point the green "Call Now!" button at the footer phone number.

On the live site the Call Now Button plugin dialled 720-343-7322, while the
footer contact box, the site config and the booking instructions all give
717-421-0316. Clarke (2026-12-21): the footer number must also be the one any
call button uses. Only the button (its tel: link and its conversion label)
changes; text the charity wrote is left as is.

Idempotent: running it twice changes nothing the second time.
"""
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "public")
OLD = ('href="tel:720-343-7322" id="callnowbutton"', 'gtag_report_conversion("tel:720-343-7322")')
NEW = ('href="tel:+17174210316" id="callnowbutton"', 'gtag_report_conversion("tel:+17174210316")')


def main() -> None:
    changed = 0
    for p in sorted(ROOT.rglob("*.html")):
        s = p.read_text(encoding="utf-8", errors="surrogateescape")
        t = s
        for a, b in zip(OLD, NEW):
            t = t.replace(a, b)
        if t != s:
            p.write_text(t, encoding="utf-8", errors="surrogateescape")
            changed += 1
    print(f"changed {changed} files")


if __name__ == "__main__":
    main()
