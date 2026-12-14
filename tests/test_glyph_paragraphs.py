"""test_glyph_paragraphs.py - sub-step 3.2 of phase 3: a paragraph led by a symbol-font glyph (PLAN-3-cowork-test.md
section 3; register A5's two residues; PLAN-2-step-b.md section 3.23, items 1 and 2).

ON INVENTED DOCUMENTS ONLY, built in a temporary directory - the SHAPE of the 2026-12-09 Cowork run's paragraphs,
never its text. Each document is put through the tree's own extract_paragraphs.py, an operator's English added (the
glyph copied at the front of `en`, as an operator copies it), the read receipt filed, and the tree's apply run over it.
What each arm asserts:

  1  A5 residue 1: a paragraph whose first run is a checkbox glyph in a symbol font at one size, then ordinary text at
     another - the English text takes the ORDINARY run's size, never the glyph's
  2  A5 residue 2: the glyph keeps its symbol face - a delivered run holds the glyph alone, in the source's symbol font
  3  ... and no English letter is ever set in a symbol font
  4  item 1: a checkbox frame in mc:AlternateContent alone in its run, beside a text run - kept, once
  5  item 1: a checkbox frame in mc:AlternateContent in the same run as text - kept, once, after the English
  6  the control: a paragraph wholly in a symbol font, with no ordinary run - its size kept as before (16.5's arm 3)
  7  the control: a glyph-led paragraph whose `en` does not start with the glyph - the English delivered as written,
     no glyph run invented

RED FIRST: against main before 3.2 (--scripts, a copy of main's scripts), arms 1 and 2 fail. Prints booleans and the
invented documents' own words - never anything from a real document.

    uv run --with lxml python tests/test_glyph_paragraphs.py
    uv run --with lxml python tests/test_glyph_paragraphs.py --variant us
    uv run --with lxml python tests/test_glyph_paragraphs.py --scripts <folder>   # e.g. main's, for RED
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

TMP = Path(tempfile.mkdtemp(prefix="s32-glyph-test-"))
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


def run_doc(name, paras, en):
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
print(f"SUB-STEP 3.2 - a paragraph led by a symbol-font glyph  [{args.variant}]"
      + (f"  scripts: {args.scripts}" if args.scripts else ""))
print("=" * 96)
root = run_doc("main", [
    p(r(GLYPH, WING + '<w:sz w:val="28"/>'), r(" Ik stem toe met de verwerking.", '<w:sz w:val="20"/>')),   # 0
    p(r("", "", FRAME), r("Vakje en tekst hier.", '<w:sz w:val="20"/>')),                                   # 1
    p(r("Tekst en vakje hier.", '<w:sz w:val="20"/>', FRAME)),                                               # 2
    p(r("Teken in symbool", WING + '<w:sz w:val="24"/>')),                                                  # 3
    p(r(GLYPH, WING + '<w:sz w:val="28"/>'), r(" Ik weiger de verwerking.", '<w:sz w:val="20"/>')),        # 4
], {0: GLYPH + " I consent to the processing.", 1: "Box and text here.", 2: "Text and box here.",
    3: "Sign in symbol", 4: "I refuse the processing."})
if root is None:
    ok("apply delivered the invented document", False)
    print(f"\n  {CHECKED} check(s), {len(FAIL)} failure(s)")
    sys.exit(1)
P = list(root.iter(q("p")))

print("\n1  A5 residue 1: the English takes the ordinary run's size, never the glyph's")
eng = [x for x in text_runs(P[0]) if any(c.isalpha() for c in run_text(x))]
ok("every English run at the ordinary run's size (20)", bool(eng) and all(val(x, "sz") == "20" for x in eng),
   str([(run_text(x)[:12], val(x, "sz")) for x in text_runs(P[0])]))
print("\n2  A5 residue 2: the glyph keeps its symbol face")
gl = [x for x in text_runs(P[0]) if GLYPH in run_text(x)]
ok("one delivered run holds the glyph alone, in Wingdings",
   len(gl) == 1 and run_text(gl[0]).strip() == GLYPH and val(gl[0], "rFonts", "ascii") == "Wingdings",
   str([(run_text(x)[:12], val(x, "rFonts", "ascii")) for x in text_runs(P[0])]))
ok("... at the glyph's own size (28)", len(gl) == 1 and val(gl[0], "sz") == "28",
   str([val(x, "sz") for x in gl]))
print("\n3  no English letter in a symbol font")
ok("the English runs carry no symbol font", all(val(x, "rFonts", "ascii") != "Wingdings" for x in eng),
   str([val(x, "rFonts", "ascii") for x in eng]))
ok("the paragraph's text reads as written", "".join(run_text(x) for x in text_runs(P[0]))
   == GLYPH + " I consent to the processing.", "".join(run_text(x) for x in text_runs(P[0])))
print("\n4  item 1: a frame alone in its run, beside a text run")
ok("the frame kept, once", frames(P[1]) == 1, str(frames(P[1])))
ok("... and the English delivered", "Box and text here." in "".join(run_text(x) for x in text_runs(P[1])))
print("\n5  item 1: a frame in the same run as text")
ok("the frame kept, once", frames(P[2]) == 1, str(frames(P[2])))
ok("... and the English delivered", "Text and box here." in "".join(run_text(x) for x in text_runs(P[2])))
print("\n6  the control: a paragraph wholly in a symbol font")
ok("its size kept (24), no symbol font on the English", [(val(x, "sz"), val(x, "rFonts", "ascii"))
                                                         for x in text_runs(P[3])] == [("24", None)],
   str([(val(x, "sz"), val(x, "rFonts", "ascii")) for x in text_runs(P[3])]))
print("\n7  the control: a glyph-led paragraph whose English does not start with the glyph")
ok("the English as written, no glyph run invented", "".join(run_text(x) for x in text_runs(P[4]))
   == "I refuse the processing." and not any(GLYPH in run_text(x) for x in text_runs(P[4])),
   "".join(run_text(x) for x in text_runs(P[4])))
ok("... at the ordinary run's size (20)", all(val(x, "sz") == "20" for x in text_runs(P[4])),
   str([val(x, "sz") for x in text_runs(P[4])]))

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for f in FAIL:
    print(f"    XX  {f}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
