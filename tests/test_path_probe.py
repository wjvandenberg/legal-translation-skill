"""test_path_probe.py - register I-46: publication_check.py's path probe and the user-folder shape it suppressed.

THE CHECK UNDER TEST IS A CONFIDENTIALITY CONTROL (charter section 5.6), so its vectors are BUILT AT RUN TIME and never
written into this file: an invented user folder of the shape the probe missed - a drive, the users folder, then an
initial, a full stop and a surname - assembled from pieces, and, where this machine's own profile folder has that
shape, that folder read from the environment. Each vector is written to a file in a temporary directory under the
repository's gitignored temp/, the check is run on that file alone, and ONLY BOOLEANS are printed - never a vector, never the check's own
output, which quotes what it found.

  1  an invented user folder of the initial-full-stop-surname shape BLOCKS (I-46: reported 0 before), and so do
     the same folder written with a hyphen and with an underscore
  2  this machine's profile folder, where it has that shape, BLOCKS (skipped and SAID when it does not)
  3  the control: a plain absolute path BLOCKS, as before
  4  the controls: the quoted regexes the suppressor exists for stay quiet - a word boundary before a phrase and a
     colon, and a whitespace escape followed by a full stop and a quantifier

RED FIRST: against main before the fix (--check, a copy of main's publication_check.py), arms 1 and 2 fail, the two reading checks and the controls passing.

    uv run python tests/test_path_probe.py
    uv run python tests/test_path_probe.py --check <path to a publication_check.py>   # e.g. main's, for RED
"""
import argparse
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--check", default=None)
args = ap.parse_args()
CHECK = Path(args.check) if args.check else ROOT / "tools" / "publication_check.py"
(ROOT / "temp").mkdir(exist_ok=True)
# inside the repository's gitignored temp/: the check resolves what it reads against the repository root
TMP = Path(tempfile.mkdtemp(prefix="i46-probe-", dir=ROOT / "temp"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
BS = chr(92)
FAIL, CHECKED = [], 0


def ok(label, cond):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}")
    if not cond:
        FAIL.append(label)


def blocks(name, text):
    """True where the check, run on a file holding `text` alone, reports a blocking absolute-path finding."""
    f = TMP / f"{name}.md"
    f.write_bytes(f"Example line.\n\nThe file sits at {text} for now.\n".encode("utf-8"))
    p = subprocess.run(["uv", "run", "python", str(CHECK), str(f)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=ENV, cwd=ROOT, timeout=300)
    out = p.stdout + p.stderr
    if "FILES READ: 1" not in out or "RESULT:" not in out:
        return None  # the check did not finish: never read as a verdict
    return bool(re.search(r"\[FAIL\]\s+absolute Windows path", out))


print("=" * 96)
print("REGISTER I-46 - the path probe and the initial-full-stop-surname user folder"
      + (f"  check: {args.check}" if args.check else ""))
print("=" * 96)

print("\n1  an invented user folder of the shape")
invented = "C:" + BS + "Users" + BS + "d" + "." + "examplename" + BS + "Documents" + BS + "note.docx"
r = blocks("invented", invented)
ok("the check read the file", r is not None)
ok("BLOCKS", r is True)
for label, joint in (("a hyphen", "-"), ("an underscore", "_")):
    r = blocks("invented", invented.replace("d.", "d" + joint))
    ok(f"BLOCKS with {label} after the initial", r is True)

print("\n2  this machine's profile folder, where it has the shape")
home = os.environ.get("USERPROFILE", "")
leaf = home.rsplit(BS, 1)[-1] if BS in home else ""
if re.fullmatch(r"[A-Za-z]\.[A-Za-z][\w-]*", leaf):
    r = blocks("profile", home + BS + "Documents" + BS + "note.docx")
    ok("the check read the file", r is not None)
    ok("BLOCKS", r is True)
else:
    print("  --   skipped: this machine's profile folder is not of the shape (said, never counted as a pass)")

print("\n3  the control: a plain absolute path")
r = blocks("plain", "C:" + BS + "Data" + BS + "files" + BS + "note.docx")
ok("BLOCKS, as before", r is True)

print("\n4  the controls: quoted regexes stay quiet")
for label, rx in (("a word boundary before a phrase and a colon", "`" + BS + "bapplicant organisation:" + BS + "s*$`"),
                  ("a whitespace escape, a full stop and a quantifier", "`k:" + BS + "s.*$`")):
    r = blocks("regex", rx)
    ok(f"quiet: {label}", r is False)

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for f in FAIL:
    print(f"    XX  {f}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
