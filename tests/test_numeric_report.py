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

print(f"\nNUMERIC REPORT: {checks} check(s), {len(failures)} failure(s)")
sys.exit(1 if failures else 0)
