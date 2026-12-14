"""test_report_first.py - sub-step 3.7 of phase 3: the conversion clean-up reports before it acts (PLAN-3-cowork-test.md
section 3; register F12; Wouter's Q7, confirmed 2026-12-14: report first, change the file only on an explicit flag).

ON INVENTED DOCUMENTS ONLY, built in a temporary directory. Two .docx shapes: one whose tracked changes look like
conversion noise (no author, balanced insertions and deletions), one that looks like a redline (a named author). Each is
put through the tree's clean_conversion_artifacts.py and its bytes compared with what went in. What each arm asserts:

  1  no flag, the conversion-noise shape: the file byte-identical, exit 0, and the verdict printed
  2  no flag, the redline shape: the file byte-identical, exit 0, the redline named in what it printed
  3  `--clean`, the conversion-noise shape: the tracked changes accepted, exit 0
  4  `--clean`, the redline shape: blocked, exit 2, the file byte-identical - the gate as before
  5  `--clean --accept-conversion-artifacts`, the redline shape: accepted, as before after inspection

RED FIRST: against main before 3.7 (--scripts, a copy of main's scripts), arm 1 fails - looking changed the file -
and arm 2 fails on its exit code. Prints booleans only.

    uv run python tests/test_report_first.py
    uv run python tests/test_report_first.py --variant us
    uv run python tests/test_report_first.py --scripts <folder>   # e.g. main's, for RED
"""
import argparse
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--variant", choices=("uk", "us"), default="uk")
ap.add_argument("--scripts", default=None)
args = ap.parse_args()
SCRIPTS = Path(args.scripts) if args.scripts else ROOT / args.variant / "scripts"
TMP = Path(tempfile.mkdtemp(prefix="s37-report-test-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
FAIL, CHECKED = [], 0


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def tc(author):
    a = f' w:author="{author}"' if author is not None else ""
    return (f'<w:p><w:ins w:id="1"{a}><w:r><w:t>Nieuw</w:t></w:r></w:ins>'
            f'<w:del w:id="2"{a}><w:r><w:delText>Oud</w:delText></w:r></w:del>'
            f'<w:r><w:t> blijft.</w:t></w:r></w:p>')


def make(name, author):
    path = TMP / f"{name}.docx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                                         f'<w:document xmlns:w="{W}"><w:body>{tc(author)}</w:body></w:document>')
    return path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(path, *flags):
    p = subprocess.run(["uv", "run", "python", str(SCRIPTS / "clean_conversion_artifacts.py"), str(path), *flags],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV, timeout=300)
    return p.returncode, p.stdout + p.stderr


def tracked(path):
    with zipfile.ZipFile(path) as z:
        x = z.read("word/document.xml").decode("utf-8")
    return x.count("<w:ins") + x.count("<w:del ")


print("=" * 96)
print(f"SUB-STEP 3.7 - the conversion clean-up reports before it acts  [{args.variant}]"
      + (f"  scripts: {args.scripts}" if args.scripts else ""))
print("=" * 96)

print("\n1  no flag, conversion noise")
noise = make("noise", "")
before = sha(noise)
rc, out = run(noise)
ok("the file byte-identical", sha(noise) == before)
ok("exit 0", rc == 0, f"rc {rc}")
ok("the verdict printed: conversion noise", "conversion" in out.lower() and "--clean" in out, out[-300:])

print("\n2  no flag, a redline")
red = make("redline", "Drafter A")
before = sha(red)
rc, out = run(red)
ok("the file byte-identical", sha(red) == before)
ok("exit 0 - looking never fails", rc == 0, f"rc {rc}")
ok("the redline named in what it printed", "redline" in out.lower(), out[-300:])

print("\n3  --clean, conversion noise")
noise2 = make("noise2", "")
rc, out = run(noise2, "--clean")
ok("the tracked changes accepted", tracked(noise2) == 0, str(tracked(noise2)))
ok("exit 0", rc == 0, f"rc {rc}")

print("\n4  --clean, a redline")
red2 = make("redline2", "Drafter A")
before = sha(red2)
rc, out = run(red2, "--clean")
ok("blocked, exit 2", rc == 2, f"rc {rc}")
ok("the file byte-identical", sha(red2) == before)

print("\n5  --clean --accept-conversion-artifacts, a redline")
red3 = make("redline3", "Drafter A")
rc, out = run(red3, "--clean", "--accept-conversion-artifacts")
ok("accepted after inspection, exit 0", rc == 0 and tracked(red3) == 0, f"rc {rc}, {tracked(red3)} left")

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for f in FAIL:
    print(f"    XX  {f}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
