"""test_source_doubling.py - phase 3, sub-step 3.9, register G15: quality check 3 leaves the source's own doubled mark
alone, and the diligence audit re-runs the check WITH the original.

ON INVENTED DOCUMENTS ONLY, built in a temporary directory: a source holding a hand-typed dotted signature rule, a
list that opens at level 2, and plain clauses; its delivery, in English; and deliveries each carrying one planted
fault. quality_check.py runs as skill Step 9 runs it and verify_diligence.py as skill Step 11a does.

  1  the faithful delivery, with --original: check 3 and the numbering check report nothing
  2  the same with only the notes (--with-source): check 3 reports nothing
  3  with neither: check 3 reports the rule, as before
  4  planted: a doubled full stop, a doubled colon, the rule one mark longer, the rule twice - each fires with --original
  5  --original takes the .docx or its document.xml
  6  the diligence audit's Step 9 row: PASS on the faithful delivery with --orig-docx, FAIL on a planted doubling

RED FIRST: against main's scripts (--scripts <folder>) arms 1, 2 and 5 and 6's PASS fail.

    uv run --with lxml python tests/test_source_doubling.py
    uv run --with lxml python tests/test_source_doubling.py --variant us
    uv run --with lxml python tests/test_source_doubling.py --scripts <folder>   # e.g. main's uk/scripts, for RED
"""
import argparse
import io
import json
import os
import re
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
SCRIPTS = Path(args.scripts).resolve() if args.scripts else ROOT / args.variant / "scripts"
sys.path.insert(0, str(ROOT / "tests"))
import make_fixtures as MF  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="s309-double-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
FAIL, CHECKED = [], 0
E = chr(0x2026)
RULE = E * 12 + ".." + E * 6
LEVEL2 = '<w:pPr><w:numPr><w:ilvl w:val="2"/><w:numId w:val="1"/></w:numPr></w:pPr>'


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def body(texts):
    return "".join(MF.p(MF.r(t), ppr=LEVEL2 if k == 1 else "") for k, t in enumerate(texts))


def run(script, *argv):
    p = subprocess.run(["uv", "run", "--with", "lxml", "python", str(SCRIPTS / script), *map(str, argv)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV, timeout=600)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def document(docx):
    with zipfile.ZipFile(docx) as z:
        return z.read("word/document.xml")


NL = ["De huurder betaalt het loon.", "Het dak blijft droog.", "Naam: " + RULE, "Dat is alles."]
EN = ["The tenant pays the wage.", "The roof stays dry.", "Name: " + RULE, "That is all."]
PLANTED = {
    "a doubled full stop": [EN[0] + ".", *EN[1:]],
    "a doubled colon": [EN[0], EN[1], "Name:: " + RULE, EN[3]],
    "the rule one mark longer": [EN[0], EN[1], "Name: " + RULE + E, EN[3]],
    "the rule twice": [EN[0], EN[1], EN[2], "That is all. " + RULE],
}
src = TMP / "src.docx"
MF.docx(src, body(NL), extra_parts={"word/_rels/document.xml.rels": MF.STYLE_LINK_RELS})
(TMP / "src.xml").write_bytes(document(src))


def workdir(name, en):
    d = TMP / name
    (d / "final" / "word").mkdir(parents=True)
    MF.docx(d / "d.docx", body(en), extra_parts={"word/_rels/document.xml.rels": MF.STYLE_LINK_RELS})
    (d / "final" / "word" / "document.xml").write_bytes(document(d / "d.docx"))
    (d / "paragraphs.json").write_bytes(json.dumps(
        [{"idx": i, "text": a, "en": b, "runs": []} for i, (a, b) in enumerate(zip(NL, en))]).encode("utf-8"))
    (d / "source_language.json").write_bytes(b'{"source_language": "dutch"}')
    return d


def qc(d, *extra):
    rc, said = run("quality_check.py", d / "final" / "word" / "document.xml", "--variant", args.variant, "--verbose",
                   *extra)
    return rc, said


def reports(said, what):
    """True where the per-check list names `what` with an issue; None where the run did not reach its total."""
    if "TOTAL" not in said:
        return None
    return bool(re.search(rf"'{re.escape(what)}' in '", said))


print("=" * 96)
print(f"SUB-STEP 3.9 - the source's own doubled mark (register G15)  [{args.variant}]"
      + (f"  scripts: {args.scripts}" if args.scripts else ""))
print("=" * 96)
good = workdir("good", EN)
rc, said = qc(good, "--original", src, "--with-source", good / "paragraphs.json")
ok("1  the faithful delivery, with --original: no doubled mark reported", reports(said, "..") is False, said[-400:])
ok("1  ...nor the list the source opens at its third level, and the check exits 0", rc == 0, f"rc {rc} {said[-500:]}")
rc, said = qc(good, "--with-source", good / "paragraphs.json")
ok("2  with the notes alone: no doubled mark reported", reports(said, "..") is False, said[-400:])
rc, said = qc(good)
ok("3  with neither: the rule is reported, as before", reports(said, "..") is True and rc == 2, said[-400:])
ok("3  ...and so is the list, so arm 1's silence is the original's doing", "numbering reported 1 issue(s)" in said,
   said[-400:])
for label, en in PLANTED.items():
    d = workdir("p" + str(len(label)), en)
    mark = "::" if "colon" in label else ".."
    rc, said = qc(d, "--original", TMP / "src.xml")
    ok(f"4  planted, {label}: fires with --original", reports(said, mark) is True and rc == 2, said[-400:])
rc, said = qc(good, "--original", TMP / "src.xml", "--with-source", good / "paragraphs.json")
ok("5  --original as the document.xml gives the same clean answer", reports(said, "..") is False and rc == 0,
   said[-400:])


def step9(d):
    _rc, said = run("verify_diligence.py", d, "--orig-docx", src, "--variant", args.variant)
    m = re.search(r"\[(\w+)\]\s+Step 9", said)
    return m.group(1) if m else said[-400:]


ok("6  the audit's Step 9 row: PASS on the faithful delivery", step9(good) == "PASS", step9(good))
bad = workdir("bad", PLANTED["a doubled full stop"])
ok("6  ...and FAIL on a planted doubling", step9(bad) == "FAIL", step9(bad))

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for x in FAIL:
    print(f"    XX  {x}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
