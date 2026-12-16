"""test_anchor_places.py - phase 3, sub-steps 3.13 and 3.14, registers A8, A29 and A1: a link, a comment's range and a
footnote's mark stand at the English of the words they stood at, where a declared span names its source run - and the
delivered check names each one that does not.

ON AN INVENTED DOCUMENT ONLY, built in a temporary directory, through the tree's own extraction, read receipt and apply,
then validate_apply.py --delivered. Every paragraph is built twice: with spans naming their `source_run`, and without.

  1  a link in mid-sentence: kept round its own words, its target unchanged, the words either side outside it
  2  a comment on words in mid-sentence: its range holds exactly their English, its mark after it
  3  a comment over two runs: the range holds both
  4  a footnote's mark after the first of two sentences: after that sentence's English
  5  two marks after one run keep the source's order
  6  unnamed: built as before - the link gone, the comment's range empty, the mark at the end - no word changed
  7  the delivered check names the unnamed link and range by idx, counted and not blocking, and is silent on the named

RED FIRST: against main's scripts (--scripts <folder>) arms 1 to 4 and 7 fail.

    uv run --with lxml python tests/test_anchor_places.py
    uv run --with lxml python tests/test_anchor_places.py --variant us
    uv run --with lxml python tests/test_anchor_places.py --scripts <folder>   # e.g. main's uk/scripts, for RED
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
from lxml import etree  # noqa: E402
import make_fixtures as MF  # noqa: E402
from read_receipt import file_receipt  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="s313-places-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
FAIL, CHECKED = [], 0
r = MF.r


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def q(tag):
    return f"{{{W}}}{tag}"


def run(script, *argv):
    p = subprocess.run(["uv", "run", "--with", "lxml", "python", str(script), *map(str, argv)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=ENV, timeout=900)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


LINK = '<w:hyperlink w:anchor="doel" w:history="1">{}</w:hyperlink>'
S, E = '<w:commentRangeStart w:id="{}"/>', '<w:commentRangeEnd w:id="{}"/>'
REF = '<w:r><w:commentReference w:id="{}"/></w:r>'
FOOT = '<w:r><w:footnoteReference w:id="{}"/></w:r>'


def shapes(n):
    """(label, source paragraph, [(english, source run), ...]) - `n` keeps every comment and footnote id its own."""
    return [
        ("link", r(f"Zie de{n} ") + LINK.format(r("bijlage")) + r(" bij de brief."),
         [(f"See the{n} ", 0), ("annex", 1), (" to the letter.", 2)]),
        ("comment", r(f"De huurder{n} betaalt ") + S.format(n) + r("het loon") + E.format(n) + REF.format(n) + r(" op tijd."),
         [(f"The tenant{n} pays ", 0), ("the wage", 1), (" on time.", 2)]),
        ("two runs", r(f"Het dak{n} ") + S.format(n + 2) + r("is droog") + r(" en warm") + E.format(n + 2)
         + REF.format(n + 2) + r(" vandaag."),
         [(f"The roof{n} ", 0), ("is dry", 1), (" and warm", 2), (" today.", 3)]),
        ("footnote", r(f"De buurman{n} tekent.") + FOOT.format(n) + r(" Daarna rust hij."),
         [(f"The neighbour{n} signs.", 0), (" Then they rest.", 1)]),
        ("two marks", r(f"De brief{n} is weg") + FOOT.format(n + 2) + REF.format(n + 4) + r(" sinds gisteren."),
         [(f"The letter{n} is gone", 0), (" since yesterday.", 1)]),
    ]


ROWS = [(named, *s) for named, n in ((True, 1), (False, 2)) for s in shapes(n)]
CT = "application/vnd.openxmlformats-officedocument.wordprocessingml."
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
part = (lambda root, kind, ids: f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:{root} xmlns:w="{W}">'
        + "".join(f'<w:{kind} w:id="{i}"><w:p><w:r><w:t>Note</w:t></w:r></w:p></w:{kind}>' for i in ids) + f"</w:{root}>")
src = TMP / "src.docx"
MF.docx(src, "".join(f"<w:p>{x}</w:p>" for _n, _l, x, _s in ROWS),
        extra_parts={"word/_rels/document.xml.rels": MF.STYLE_LINK_RELS.replace(
            "</Relationships>", f'<Relationship Id="rId90" Type="{REL}comments" Target="comments.xml"/><Relationship '
            f'Id="rId91" Type="{REL}footnotes" Target="footnotes.xml"/></Relationships>'),
            "word/comments.xml": part("comments", "comment", range(1, 7)),
            "word/footnotes.xml": part("footnotes", "footnote", range(1, 5))},
        extra_ct=f'<Override PartName="/word/comments.xml" ContentType="{CT}comments+xml"/>'
                 f'<Override PartName="/word/footnotes.xml" ContentType="{CT}footnotes+xml"/>')
print("=" * 96)
print(f"SUB-STEPS 3.13 AND 3.14 - links, comments and footnote marks in their place (A8, A29, A1)  [{args.variant}]"
      + (f"  scripts: {args.scripts}" if args.scripts else ""))
print("=" * 96)
np = TMP / "paragraphs.json"
rc, said = run(ROOT / args.variant / "scripts" / "extract_paragraphs.py", src, np)
ok("extraction wrote the notes", np.is_file(), said[-900:])
notes = json.loads(np.read_text(encoding="utf-8"))
for e, (named, label, _x, spans) in zip(notes, ROWS):
    e["en"], at = "".join(s for s, _ in spans), 0
    if named:
        e["en_runs"] = []
        for s, k in spans:
            e["en_runs"].append({"start": at, "end": at + len(s), "bold": False, "italic": False, "source_run": k})
            at += len(s)
np.write_bytes(json.dumps(notes, ensure_ascii=False, indent=1).encode("utf-8"))
file_receipt(np, ROOT / args.variant)
out = TMP / "out.xml"
rc, said = run(SCRIPTS / "apply_translations_textmatch.py", src, np, out)
ok("apply delivered the document", rc == 0 and out.is_file(), said[-900:])
P = list(etree.parse(str(out)).getroot().iter(q("p")))


def flat(p):
    """The paragraph as one string: its text, with [ ] round a link, { } round a comment's range, * a reference, ^ a
    footnote mark."""
    out = []

    def walk(el):
        for c in el:
            name = etree.QName(c).localname
            if name == "t":
                out.append(c.text or "")
            elif name == "hyperlink":
                out.append("["), walk(c), out.append("]")
            else:
                out.append({"commentRangeStart": "{", "commentRangeEnd": "}", "commentReference": "*",
                            "footnoteReference": "^"}.get(name, ""))
                walk(c)
    walk(p)
    return "".join(out)


WANT = {"link": "See the1 [annex] to the letter.", "comment": "The tenant1 pays {the wage}* on time.",
        "two runs": "The roof1 {is dry and warm}* today.", "footnote": "The neighbour1 signs.^ Then they rest.",
        "two marks": "The letter1 is gone^* since yesterday."}
for k, (named, label, _x, spans) in enumerate(ROWS):
    got = flat(P[k])
    if named:
        ok(f"{dict(zip(WANT, '12345'))[label]}  {label}, its run named: in its place", got == WANT[label], repr(got))
    else:
        plain = got.translate({ord(c): None for c in "[]{}*^"})
        ok(f"6  {label}, unnamed: no word changed, nothing put in mid-sentence", plain == "".join(s for s, _ in spans)
           and got.rstrip("{}*^") == plain, repr(got))
link = P[0].find(q("hyperlink"))
ok("1  the link keeps its target", link is not None and link.get(q("anchor")) == "doel")

delivered = TMP / "delivered.docx"
import zipfile  # noqa: E402
with zipfile.ZipFile(src) as z, zipfile.ZipFile(delivered, "w") as zo:
    for n in z.namelist():
        zo.writestr(n, out.read_bytes() if n == "word/document.xml" else z.read(n))
rep = TMP / "rep.json"
rc, said = run(SCRIPTS / "validate_apply.py", np, "--delivered", delivered, "--original", src, "--report-json", rep)
found = json.loads(rep.read_text(encoding="utf-8"))["findings"] if rep.is_file() else []
seen = sorted((f["shape"], f["idx"], f["blocking"]) for f in found if f.get("class") == "layout")
idx = [e["idx"] for e in notes]
ok("7  the check names the unnamed link and the two unnamed ranges, never blocking, and nothing else",
   seen == [("comment-range", idx[6], False), ("comment-range", idx[7], False), ("link", idx[5], False)],
   f"{seen} {said[-300:]}")

TREE = SCRIPTS.parent
for name, where, needle in (
        ("the finding's own words", "scripts/validate_apply.py", "disclose it only if that fails"),
        ("skill step document 4", "skill-docs/04-translate.md", "once; only if that fails, record what you tried in the delivery notes, item 3, and tell the user"),
        ("skill step document 10", "skill-docs/10-repack-and-validate.md", "once; only if that fails, record what you tried and tell the user")):
    said = " ".join((TREE / where).read_text(encoding="utf-8").split())
    ok(f"8  {name}: the operator repairs first and discloses only if that fails", needle in said)

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for x in FAIL:
    print(f"    XX  {x}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
