"""test_deleted_paragraph.py - register A32: a paragraph whose WHOLE text is a tracked deletion gets its English. Apply
skipped it as empty, its visible text being empty in both languages, so its struck words stayed in the source language
and the check after apply stopped the run on correct notes, with no compliant way out.

ON INVENTED DOCUMENTS ONLY, through the tree's own extraction, apply, post_process --fix, validate_apply --strict and
repack, the delivered file read back in both readings - accept gives nothing there, reject gives the English:

  1  one such paragraph, its English in `en_segments` and `en_deleted`
  2  two in a row, the same struck words, two different English texts: each gets its own
  3  one beside a genuinely empty paragraph, which stays empty
  4  one whose paragraph mark is deleted too, its English in `en_deleted` alone, beside a segment with
     none; the mark's deletion kept
  5  one in a table cell
  6  a struck bold heading stays bold
  7  the tracked change itself - its author, its date, its number - is the source's
  8  struck words already in English are left as they are
  9  with NO English given the paragraph is still named as missing, before and by apply's own count

Text inserted by one author and deleted by the next is register F1's, not this row's, and is not asked here.

RED FIRST: against main's tree (--scripts <folder>) arms 1 to 7 fail in part; 8 and 9 hold on both.

    uv run --with lxml python tests/test_deleted_paragraph.py
    uv run --with lxml python tests/test_deleted_paragraph.py --variant us
    uv run --with lxml python tests/test_deleted_paragraph.py --scripts <folder>   # e.g. main's uk/scripts, for RED
"""
import argparse
import io
import json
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
SCRIPTS = Path(args.scripts).resolve() if args.scripts else ROOT / args.variant / "scripts"
sys.path.insert(0, str(ROOT / "tests"))
from lxml import etree  # noqa: E402
import make_fixtures as MF  # noqa: E402
from read_receipt import file_receipt  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="a32-deleted-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
WHO = 'w:author="A" w:date="2020-01-01T00:00:00Z"'
FAIL, CHECKED, N = [], 0, [0]


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def q(tag):
    return f"{{{W}}}{tag}"


def run(script, *argv):
    p = subprocess.run([sys.executable, str(script), *map(str, argv)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=ENV, timeout=600)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def kept(text):
    return f'<w:p><w:r><w:t xml:space="preserve">{text}</w:t></w:r></w:p>'


def struck(*pieces, look="", mark=False):
    """A paragraph holding nothing but a deletion, one wrapper a piece."""
    out = []
    for s in pieces:
        N[0] += 1
        d = (f'<w:del w:id="{N[0]}" {WHO}><w:r>{f"<w:rPr>{look}</w:rPr>" if look else ""}'
             f'<w:delText xml:space="preserve">{s}</w:delText></w:r></w:del>')
        out.append(d)
    if mark:
        N[0] += 1
    ppr = f'<w:pPr><w:rPr><w:del w:id="{N[0]}" {WHO}/></w:rPr></w:pPr>' if mark else ""
    return f"<w:p>{ppr}{''.join(out)}</w:p>"


RENT = "De huurder betaalt de huur elke maand aan de verhuurder."
RENT_EN = "The tenant pays the rent to the landlord every month."
SAME = "De verhuurder onderhoudt het dak van het gebouw."
# (arm, label, the paragraph's XML, its English or None where nothing is deleted, given in `en_segments` too?)
PARAS = [
    ("", "", kept(RENT), None, False),
    ("1", "a paragraph that is all deletion", struck("De huurder mag het gehuurde niet zonder toestemming verbouwen."),
     "The tenant may not alter the premises without consent.", True),
    ("2", "the first of two in a row with the same struck words", struck(SAME),
     "The landlord maintains the roof of the building.", True),
    ("2", "the second of them, its own English", struck(SAME), "The landlord keeps the roof in good repair.", True),
    ("3", "beside an empty paragraph", struck("De sleutels gaan naar de huurder."), "The keys go to the tenant.", True),
    ("3", "the empty paragraph", "<w:p/>", "", False),
    ("4", "its paragraph mark deleted too", struck("De tuin hoort niet bij ", "het gehuurde.", mark=True),
     "The garden is not part of the premises.", False),
    ("5", "in a table cell", "<w:tbl><w:tblPr/><w:tblGrid><w:gridCol w:w=\"4000\"/></w:tblGrid><w:tr><w:tc>"
     + struck("Het gebouw heeft twee verdiepingen.") + "</w:tc></w:tr></w:tbl>", "The building has two floors.", True),
    ("6", "a bold heading", struck("Onderhoud van het gebouw", look="<w:b/>"), "Maintenance of the building", True),
    ("8", "already in English", struck("The tenant may not sublet."), "The tenant may not sublet.", True),
    ("", "", kept("Deze overeenkomst eindigt op de laatste dag van het jaar."), None, False),
]


def notes_of(folder, body, english):
    src = folder / "source.docx"
    MF.docx(src, body, extra_parts={"word/_rels/document.xml.rels": MF.STYLE_LINK_RELS})
    path = folder / "paragraphs.json"
    rc, said = run(SCRIPTS / "extract_paragraphs.py", src, path)
    if not path.is_file():
        sys.exit(f"VOID - extraction gave no notes, rc {rc}:\n{said[-3000:]}")
    notes = json.loads(path.read_text(encoding="utf-8"))
    if len(notes) != len(english):
        sys.exit(f"VOID - {len(notes)} notes for {len(english)} paragraphs")
    for e, (en, in_segments) in zip(notes, english):
        if not e.get("deleted_text"):
            e["en"] = en
            continue
        e["en"] = ""
        if en is None:
            continue
        e["en_deleted"] = en
        e["en_segments"] = [{"type": e["tc_segments"][0]["type"], **({"en": en} if in_segments else {})}]
    path.write_bytes(json.dumps(notes, ensure_ascii=False, indent=1).encode("utf-8"))
    file_receipt(path, SCRIPTS.parent)
    out = folder / "final" / "word" / "document.xml"
    out.parent.mkdir(parents=True)
    return src, path, out


ends = {0: RENT_EN, len(PARAS) - 1: "This agreement ends on the last day of the year."}
src, notes, out = notes_of(TMP / "a", "".join(x for _a, _l, x, _e, _s in PARAS),
                           [(ends.get(i, en), s) for i, (_a, _l, _x, en, s) in enumerate(PARAS)])
before = etree.fromstring(zipfile.ZipFile(src).read("word/document.xml"))
rc, said = run(SCRIPTS / "apply_translations_textmatch.py", src, notes, out)
ok("1  apply accepts the notes", rc == 0, said[-700:])
delivered = TMP / "delivered.docx"
if rc == 0:
    for label, argv in (("post_process --fix", ("post_process.py", out, "--fix", "--variant", args.variant)),
                        ("validate_apply --strict", ("validate_apply.py", notes, out, "--strict")),
                        ("repack", ("repack_docx.py", src, out, delivered, "--paragraphs", notes))):
        rc, said = run(SCRIPTS / argv[0], *argv[1:])
        ok(f"1  {label} exits 0", rc == 0, said[-700:])
xml = zipfile.ZipFile(delivered).read("word/document.xml") if delivered.is_file() else (
    out.read_bytes() if out.is_file() else None)
P = list(etree.fromstring(xml).iter(q("p"))) if xml else []
S = list(before.iter(q("p")))
ok("1  every paragraph is delivered", len(P) == len(S) == len(PARAS), f"{len(P)} of {len(S)}")
P = P if len(P) == len(PARAS) else [etree.Element(q("p"))] * len(PARAS)
for p, (arm, label, _x, en, _s) in zip(P, PARAS):
    if en is None:
        continue
    visible = "".join(t.text or "" for t in p.iter(q("t")))
    gone = "".join(t.text or "" for t in p.iter(q("delText")))
    ok(f"{arm}  {label}: accepting gives nothing, rejecting gives the English", visible == "" and gone == en,
       f"{visible!r} / {gone!r}")
ok("4  the mark's own deletion is kept", P[6].find(f"{q('pPr')}/{q('rPr')}/{q('del')}") is not None)
heads = [r for r in P[8].iter(q("r")) if "".join(r.itertext())]
bold = [r.find(f"{q('rPr')}/{q('b')}") for r in heads]
ok("6  the struck heading is still bold",
   bool(bold) and all(b is not None and b.get(q("val")) not in ("0", "false") for b in bold))


def changes(paras):
    return [[(c.tag, sorted(c.attrib.items())) for c in p.iter(q("ins"), q("del"))] for p in paras]


ok("7  every change keeps its author, date and number", changes(P) == changes(S)
   and all("".join(t.text or "" for t in p.iter(q("delText"))) == en
           for p, (_a, _l, _x, en, _s) in zip(P, PARAS) if en))

src, notes, out = notes_of(TMP / "b", kept(RENT) + struck("De huurder mag het dak niet betreden."),
                           [(RENT_EN, False), (None, False)])
rc, said = run(SCRIPTS / "apply_translations_textmatch.py", src, notes, out)
ok("9  with no English given apply still counts it as skipped", "Skipped (empty): 1" in said, said[-500:])
rc, said = run(SCRIPTS / "validate_translations.py", notes, "--final-pass")
ok("9  ...and the translation check names it as missing", "Missing translation: 1" in said and "-> idx 1" in said,
   said[-500:])

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for x in FAIL:
    print(f"    XX  {x}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
