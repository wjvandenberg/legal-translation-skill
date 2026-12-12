# -*- coding: utf-8 -*-
"""IS A NUMBER LEFT IN ITS SOURCE LOCALE SEEN BEFORE DELIVERY? (sub-step 19.7; register F17's report half)

quality_check.py, given --with-source, ends with a numeric-token report: tokens counted by locale shape, source against
output, and every output figure still in a comma-decimal shape listed. It is a REPORT: it must never add to the total,
change the verdict or the exit code, write a file, or convert a number. This test builds a synthetic workdir (every
word invented) in two versions that differ only in one figure - left as "12,50" or converted to "12.50" - and runs each
tree's checker on both.

    uv run python tests/test_numeric_report.py
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
SRC = "Il prezzo concordato è di 12,50 per tonnellata, pagabile entro trenta giorni."
EN = "The agreed price is {fig} per tonne, payable within thirty days."
checks, failures = 0, []


def check(ok, label):
    global checks
    checks += 1
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        failures.append(label)


def workdir(base, fig):
    d = Path(base) / fig.replace(",", "c").replace(".", "p")
    d.mkdir()
    en = EN.format(fig=fig)
    (d / "document.xml").write_bytes((f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="{W}">'
                                      f'<w:body><w:p><w:r><w:t>{en}</w:t></w:r></w:p></w:body></w:document>').encode("utf-8"))
    (d / "paragraphs.json").write_bytes(json.dumps([{"idx": 0, "text": SRC, "en": en}], ensure_ascii=False).encode("utf-8"))
    return d


def digest(d):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).iterdir())}


def run(tree, d, with_source=True):
    cmd = [sys.executable, "-B", str(ROOT / tree / "scripts" / "quality_check.py"), str(d / "document.xml"),
           "--variant", tree]
    if with_source:
        cmd += ["--with-source", str(d / "paragraphs.json")]
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    return r.returncode, r.stdout + r.stderr


def verdict(out):
    keep = ("TOTAL", "*** ")
    return [ln.strip() for ln in out.splitlines() if any(k in ln for k in keep)]


with tempfile.TemporaryDirectory() as base:
    for tree in ("uk", "us"):
        left, conv = workdir(base, "12,50"), workdir(base, "12.50")
        before = (digest(left), digest(conv))
        rc_l, out_l = run(tree, left)
        rc_c, out_c = run(tree, conv)
        check("NUMERIC TOKENS (report, not counted)" in out_l and "1 output figure(s) still in a comma-decimal shape"
              in out_l and "'12,50'" in out_l, f"{tree}: the planted unconverted comma decimal is reported")
        check("NUMERIC TOKENS (report, not counted)" in out_c and "still in a comma-decimal shape" not in out_c,
              f"{tree}: its converted twin is counted and nothing is listed")
        check(rc_l == rc_c and verdict(out_l) == verdict(out_c) and verdict(out_l),
              f"{tree}: the verdict and exit code are identical with and without the planted figure "
              f"(rc {rc_l} / {rc_c})")
        check((digest(left), digest(conv)) == before, f"{tree}: every file in both workdirs hash-identical after the runs")
        rc_n, out_n = run(tree, left, with_source=False)
        check("NUMERIC TOKENS - not run" in out_n, f"{tree}: without --with-source it says it did not run")
        for d in (left, conv):
            for p in d.iterdir():
                p.unlink()
            d.rmdir()

# THE FOUR FINDINGS OF 19.7's REVIEW (fixed 2026-12-12 in a pull request of their own; Wouter, 2026-12-04 and Q4 of
# 2026-12-11). Each workdir is built so the report as 19.7 merged it gets the count wrong.
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"


def counts(out, name):
    m = re.search(rf"{name}\s+source\s+(\d+)\s+output\s+(\d+)", out)
    return (int(m.group(1)), int(m.group(2))) if m else None


def custom(base, tag, body, entries):
    d = Path(base) / tag
    d.mkdir()
    (d / "document.xml").write_bytes((f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                                      f'<w:document xmlns:w="{W}" xmlns:mc="{MC}"><w:body>{body}</w:body></w:document>'
                                      ).encode("utf-8"))
    (d / "paragraphs.json").write_bytes(json.dumps(entries, ensure_ascii=False).encode("utf-8"))
    return d


def para(text):
    return f'<w:p><w:r><w:t xml:space="preserve">{text}</w:t></w:r></w:p>'


BOX = "<w:txbxContent>" + para("The fee is 12,50 per tonne.") + "</w:txbxContent>"
TEXTBOX = (f'<w:p><w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing>{BOX}</w:drawing></mc:Choice>'
           f"<mc:Fallback><w:pict>{BOX}</w:pict></mc:Fallback></mc:AlternateContent></w:r></w:p>")

with tempfile.TemporaryDirectory() as base:
    for tree in ("uk", "us"):
        d = custom(base, f"{tree}-box", TEXTBOX, [{"idx": 0, "text": "Il compenso è di 12,50 per tonnellata.", "en": ""}])
        rc, out = run(tree, d)
        check("1 output figure(s) still in a comma-decimal shape" in out and counts(out, "comma decimal") == (1, 1),
              f"{tree}: a text box's figure is read once - not again in the paragraph anchoring the box, nor in its "
              f"fallback copy (comma decimal {counts(out, 'comma decimal')})")
        d = custom(base, f"{tree}-join", para("Total 12.") + para("500 units."),
                   [{"idx": 0, "text": "Totale 12", "en": ""}, {"idx": 1, "text": "500 unità", "en": ""}])
        rc, out = run(tree, d)
        check(counts(out, "space grouping") == (0, 0),
              f"{tree}: two neighbouring source entries do not join into one space-grouped number "
              f"(space grouping {counts(out, 'space grouping')})")
        d = custom(base, f"{tree}-clause", para("3.1 Definitions") + para("Under Clause 4.2 the fee is 12.50 per tonne."),
                   [{"idx": 0, "text": "3.1 Definizioni", "en": ""},
                    {"idx": 1, "text": "Ai sensi dell'articolo 4.2 il compenso è di 12,50 per tonnellata.", "en": ""}])
        rc, out = run(tree, d)
        check(counts(out, "point decimal") == (0, 1),
              f"{tree}: clause numbers are not counted as point decimals, the converted figure still is "
              f"(point decimal {counts(out, 'point decimal')})")
        d = custom(base, f"{tree}-empty", para("The fee is 12,50 per tonne."), [])
        rc, out = run(tree, d)
        check("NUMERIC TOKENS (report, not counted)" in out and "NUMERIC TOKENS - not run" not in out
              and "the source file holds no entries" in out and counts(out, "comma decimal") == (0, 1),
              f"{tree}: an empty paragraphs.json is reported as empty, never as a missing --with-source")

print(f"\nNUMERIC REPORT: {checks} check(s), {len(failures)} failure(s)")
sys.exit(1 if failures else 0)
