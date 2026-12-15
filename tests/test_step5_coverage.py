"""test_step5_coverage.py - phase 3, sub-step 3.8, register C5: Hard Rule 3 is a gate. Apply, at skill Step 5, refuses
any translated paragraph that no per-batch run of validate_translations.py (skill Step 4b) has validated.

ON AN INVENTED DOCUMENT ONLY, built with tests/make_fixtures.py in a temporary directory, through the tree's own
extraction and its read receipt. Each arm runs the tree's apply once and reads its exit, its output and whether a
document was written:

  1  nothing validated: refused, every idx named, nothing written, and the state file not written by the refusal
  2  every batch validated: applied
  3  one more paragraph translated after the last run: refused, that idx alone named
  4  a paragraph kept as the source (en = text) counts too: refused while unvalidated
  5  a paragraph with no English is not this gate's: the rest validated, apply goes on as before
  6  the per-batch run itself is unchanged: it validates new paragraphs, exits 0 and records them

RED FIRST: against main's scripts (--scripts <folder>) arms 1, 3 and 4 fail - apply validated the paragraphs itself.

    uv run --with lxml python tests/test_step5_coverage.py
    uv run --with lxml python tests/test_step5_coverage.py --variant us
    uv run --with lxml python tests/test_step5_coverage.py --scripts <folder>   # e.g. main's uk/scripts, for RED
"""
import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--variant", choices=("uk", "us"), default="uk")
ap.add_argument("--scripts", default=None)
args = ap.parse_args()
SCRIPTS = Path(args.scripts).resolve() if args.scripts else ROOT / args.variant / "scripts"
sys.path.insert(0, str(ROOT / "tests"))
import make_fixtures as MF  # noqa: E402
import read_receipt as RR  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="s308-cover-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
FAIL, CHECKED = [], 0
PAIRS = [("De huurder betaalt het loon.", "The tenant pays the wage."),
         ("De huurder tekent de brief.", "The tenant signs the letter."),
         ("Voorbeeld Handel", "Voorbeeld Handel"),
         ("Het dak blijft droog.", "The roof stays dry.")]


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def run(script, *argv):
    p = subprocess.run(["uv", "run", "--with", "lxml", "python", str(script), *map(str, argv)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=ENV, timeout=900)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


src = TMP / "src.docx"
MF.docx(src, "".join(MF.p(MF.r(s)) for s, _ in PAIRS), extra_parts={"word/_rels/document.xml.rels": MF.STYLE_LINK_RELS})
rc, said = run(ROOT / args.variant / "scripts" / "extract_paragraphs.py", src, TMP / "x.json")
BLANK = json.loads((TMP / "x.json").read_text(encoding="utf-8")) if (TMP / "x.json").is_file() else sys.exit(said)


def workdir(name, filled):
    """A fresh workdir whose notes carry the English of the idx in `filled`, the read receipt filed, nothing validated."""
    d = TMP / name
    d.mkdir()
    write(d, filled)
    files = RR.minimum_set(d / "paragraphs.json", ROOT / args.variant)
    rc, out = RR.issue(d / "paragraphs.json", ROOT / args.variant, files)
    assert rc == 0, out
    RR.quote_all(d / "paragraphs.json", ROOT / args.variant)
    return d


def write(d, filled):
    notes = json.loads(json.dumps(BLANK))
    for k in filled:
        notes[k]["en"] = PAIRS[k][1]
    (d / "paragraphs.json").write_bytes(json.dumps(notes, ensure_ascii=False, indent=1).encode("utf-8"))


def batch(d):
    return run(SCRIPTS / "validate_translations.py", d / "paragraphs.json")


def apply(d):
    out = d / "out.xml"
    rc, said = run(SCRIPTS / "apply_translations_textmatch.py", src, d / "paragraphs.json", out)
    return rc, said, out.is_file()


def state(d):
    f = d / ".validate-state.json"
    return json.loads(f.read_text(encoding="utf-8"))["validated_indices"] if f.is_file() else None


print("=" * 96)
print(f"SUB-STEP 3.8 - coverage at skill Step 5 (register C5)  [{args.variant}]"
      + (f"  scripts: {args.scripts}" if args.scripts else ""))
print("=" * 96)
GATE = "were never validated at skill Step 4b: idx "
d = workdir("a1", (0, 1, 2, 3))
rc, said, wrote = apply(d)
ok("1  nothing validated: apply refuses", rc != 0 and not wrote, f"rc {rc}, written {wrote}")
ok("1  ...naming every idx", GATE + "0, 1, 2, 3\n" in said, said[-300:])
ok("1  ...and the refusal writes no state", state(d) is None, str(state(d)))
rcb, saidb = batch(d)
ok("6  the per-batch run itself: exit 0, the four recorded", rcb == 0 and state(d) == [0, 1, 2, 3], saidb[-200:])
rc, said, wrote = apply(d)
ok("2  every paragraph validated: applied", rc == 0 and wrote, said[-400:])
d = workdir("a3", (0, 1))
batch(d)
write(d, (0, 1, 3))
rc, said, wrote = apply(d)
ok("3  one translated after the last run: refused, that idx alone named", rc != 0 and not wrote and GATE + "3\n" in said,
   f"rc {rc}, written {wrote}")
batch(d)
rc, said, wrote = apply(d)
ok("5  a paragraph with no English is not this gate's: the rest validated, applied", rc == 0 and wrote, said[-400:])
d = workdir("a4", (0, 1, 3))
batch(d)
write(d, (0, 1, 2, 3))
rc, said, wrote = apply(d)
ok("4  a paragraph kept as the source, unvalidated: refused", rc != 0 and not wrote and GATE + "2\n" in said,
   f"rc {rc}, written {wrote}")

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for x in FAIL:
    print(f"    XX  {x}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
