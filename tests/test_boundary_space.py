"""test_boundary_space.py - sub-step 3.5 of phase 3: a boundary space the source paragraph had (PLAN-3-cowork-test.md
section 3; register F27's space half; PLAN-2-step-b.md section 3.23, item 6; Wouter's Q6, confirmed 2026-12-14: keep a
boundary space only where the source paragraph had one).

ON INVENTED DOCUMENTS ONLY, built in a temporary directory - the SHAPE of the 2026-12-09 Cowork run's labels, never its
text. Each document is put through the tree's own extract_paragraphs.py, an operator's English added, the read receipt
filed, and the tree's apply run over it. What each arm asserts:

  1  a source paragraph opening on spaces, the English opening on spaces - the leading spaces delivered
  2  a source paragraph closing on a space, the English closing on one - the trailing space delivered
  3  the control: a source paragraph with no boundary space, the English with a stray one either side - both stripped
  4  the separators as before (F27, #57): a leading tab and a trailing line break survive with no source space
  5  a declared span after a kept leading space still lands on its words (the offsets, register A20)

RED FIRST: against main before 3.5 (--scripts, a copy of main's scripts), arms 1, 2 and 5 fail. Prints booleans and the
invented documents' own words - never anything from a real document.

    uv run --with lxml python tests/test_boundary_space.py
    uv run --with lxml python tests/test_boundary_space.py --variant us
    uv run --with lxml python tests/test_boundary_space.py --scripts <folder>   # e.g. main's, for RED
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
SCRIPTS = Path(args.scripts) if args.scripts else ROOT / args.variant / "scripts"
sys.path.insert(0, str(ROOT / "tests"))
from read_receipt import file_receipt  # noqa: E402
from lxml import etree  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="s35-space-test-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
FAIL, CHECKED = [], 0
GLYPH = chr(0xF0A8)  # a Wingdings box, as a symbol-font checkbox is typed
WING = '<w:rFonts w:ascii="Wingdings" w:hAnsi="Wingdings"/>'
STYLES = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="{W}">'
          '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"/></w:styles>')
RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/></Relationships>')
FRAME = ('<mc:AlternateContent><mc:Choice Requires="wps"><w:drawing/></mc:Choice>'
         '<mc:Fallback><w:pict/></mc:Fallback></mc:AlternateContent>')


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def r(text, rpr="", extra=""):
    return (f"<w:r>{'<w:rPr>' + rpr + '</w:rPr>' if rpr else ''}{extra}"
            f"{'<w:t xml:space=' + chr(34) + 'preserve' + chr(34) + '>' + text + '</w:t>' if text else ''}</w:r>")


def p(*runs):
    return "<w:p>" + "".join(runs) + "</w:p>"


def write_docx(path, paras):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                                         f'<w:document xmlns:w="{W}" xmlns:r="{RNS}" xmlns:mc="{MC}"><w:body>'
                                         f'{"".join(paras)}</w:body></w:document>')
        z.writestr("word/_rels/document.xml.rels", RELS)
        z.writestr("word/styles.xml", STYLES)
    return path


def run_doc(name, paras, en, en_runs=None):
    d = TMP / name
    d.mkdir()
    src = write_docx(d / "src.docx", paras)
    notes_path = d / "paragraphs.json"
    subprocess.run(["uv", "run", "--with", "lxml", "python", str(ROOT / args.variant / "scripts" /
                                                                "extract_paragraphs.py"), str(src), str(notes_path)],
                   capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV, timeout=600)
    notes = json.loads(notes_path.read_text(encoding="utf-8"))
    for e in notes:
        e["en"] = en[e["idx"]]
        if en_runs and e["idx"] in en_runs:
            e["en_runs"] = en_runs[e["idx"]]
    notes_path.write_bytes(json.dumps(notes, ensure_ascii=False, indent=1).encode("utf-8"))
    file_receipt(notes_path, ROOT / args.variant)
    out = d / "out.xml"
    pr = subprocess.run(["uv", "run", "--with", "lxml", "python", str(SCRIPTS / "apply_translations_textmatch.py"),
                         str(src), str(notes_path), str(out)], capture_output=True, text=True, encoding="utf-8",
                        errors="replace", env=ENV, timeout=900)
    if not out.is_file():
        print(f"  apply wrote nothing for {name} (rc={pr.returncode})\n{pr.stdout[-1500:]}{pr.stderr[-1500:]}")
        return None
    return etree.parse(str(out)).getroot()


def q(tag, ns=W):
    return f"{{{ns}}}{tag}"


def text_runs(par):
    return [x for x in par.iter(q("r")) if any((t.text or "") for t in x.findall(q("t")))]


def run_text(run):
    return "".join(t.text or "" for t in run.findall(q("t")))


def val(run, tag, attr="val"):
    rpr = run.find(q("rPr"))
    el = rpr.find(q(tag)) if rpr is not None else None
    return None if el is None else el.get(q(attr))


def frames(par):
    return len(par.findall(f".//{q('AlternateContent', MC)}"))


print("=" * 96)
print(f"SUB-STEP 3.5 - a boundary space the source paragraph had  [{args.variant}]"
      + (f"  scripts: {args.scripts}" if args.scripts else ""))
print("=" * 96)
root = run_doc("main", [
    p(r("  Ik stem toe.", '<w:sz w:val="20"/>')),                                   # 0 leading spaces
    p(r("Naam: ", '<w:sz w:val="20"/>')),                                           # 1 trailing space
    p(r("Gewone tekst.", '<w:sz w:val="20"/>')),                                    # 2 none
    p(r("Tab en regel.", '<w:sz w:val="20"/>')),                                    # 3 separators
    p(r("  Het ", '<w:sz w:val="20"/>'), r("Begrip", '<w:b/><w:sz w:val="20"/>'), r(" telt.", '<w:sz w:val="20"/>')),
], {0: "  I consent.", 1: "Name: ", 2: " Plain text. ", 3: chr(9) + "Tab and line." + chr(10), 4: "  The Term counts."},
    en_runs={4: [{"start": 0, "end": 6, "bold": False, "italic": False},
                 {"start": 6, "end": 10, "bold": True, "italic": False},
                 {"start": 10, "end": 18, "bold": False, "italic": False}]})
if root is None:
    ok("apply delivered the invented document", False)
    print(f"\n  {CHECKED} check(s), {len(FAIL)} failure(s)")
    sys.exit(1)
P = list(root.iter(q("p")))


def ptext(par):
    out = []
    for el in par.iter():
        if el.tag == q("t"):
            out.append(el.text or "")
        elif el.tag == q("tab") and el.getparent().tag == q("r"):
            out.append(chr(9))
        elif el.tag == q("br"):
            out.append(chr(10))
    return "".join(out)


print("\n1  leading spaces the source had")
ok("delivered as '  I consent.'", ptext(P[0]) == "  I consent.", repr(ptext(P[0])))
print("\n2  a trailing space the source had")
ok("delivered as 'Name: '", ptext(P[1]) == "Name: ", repr(ptext(P[1])))
print("\n3  the control: stray spaces the source never had")
ok("delivered as 'Plain text.'", ptext(P[2]) == "Plain text.", repr(ptext(P[2])))
print("\n4  the separators, as before")
ok("a leading tab and a trailing line break kept", ptext(P[3]) == chr(9) + "Tab and line." + chr(10), repr(ptext(P[3])))
print("\n5  a declared span after kept leading spaces")
bold = ["".join(t.text or "" for t in x.findall(q("t"))) for x in P[4].iter(q("r"))
        if x.find(q("rPr")) is not None and x.find(q("rPr")).find(q("b")) is not None
        and x.find(q("rPr")).find(q("b")).get(q("val")) not in ("0", "false")]
ok("the bold span is the term, no more, no less", bold == ["Term"], repr(bold))
ok("... and the paragraph reads as written", ptext(P[4]) == "  The Term counts.", repr(ptext(P[4])))

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for f in FAIL:
    print(f"    XX  {f}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
