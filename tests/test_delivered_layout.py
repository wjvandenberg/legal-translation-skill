"""test_delivered_layout.py - sub-step 18.3: the LAYOUT ARM of `validate_apply.py --delivered --original`.

ON INVENTED DOCUMENTS ONLY. Every comparison the check made before reads text or run properties, so a layout device
whose effect is width or height passed all of them (PLAN-2-step-b.md section 3.18). This arm adds class `layout`,
BLOCKING, with two shapes the XML of both documents decides. Every document here is invented and built in a
temporary directory; nothing is read from the corpus. What each arm asserts:

  1  width-char (register D4): a source padding with full-width characters (U+3000, U+FF3F) delivered with ASCII
     spaces is found, blocking, its counts given; delivered with ONE fewer is found too, whatever the count. Its
     inherited twin, a source whose padding is already ASCII, is silent; padding kept is silent
  2  exact-clip (register D6): a run larger delivered in a paragraph whose line height is exact - by its own
     spacing, by its style, by its style's basedOn parent, by the default paragraph style - is found, blocking.
     Its twins are silent: the same size; a smaller size; a larger run where the line height is not exact; a
     paragraph whose own spacing overrides an exact style; a paragraph naming no direct size
  3  BLOCKING, and nothing else moved: --strict exits 1 on a layout finding alone and 0 without it; a document with
     no device reports no layout finding and the same exit as before
  4  PAIRED AS THE TEXT ARM PAIRS: one text naming two source paragraphs that measure differently is AMBIGUOUS,
     never judged
  5  NOT RUN, and said, with no original; the exit code is the text arm's alone
  6  short-tail (register D2) is NOT BUILT and the report says so - its remainder is declared in 18.3's entry
  7  repack's repair text names the class, in both trees
  8  nothing printed or reported is a word of text or a style id
  9  the arm's block is byte-identical in both trees

    uv run --with lxml python tests/test_delivered_layout.py
    uv run --with lxml python tests/test_delivered_layout.py --variant us
    uv run --with lxml python tests/test_delivered_layout.py --script <path>   # e.g. the pin's copy, for RED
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
ap.add_argument("--script", default=None)
args = ap.parse_args()
SCRIPT = Path(args.script) if args.script else ROOT / args.variant / "scripts" / "validate_apply.py"
TMP = Path(tempfile.mkdtemp(prefix="s183-layout-test-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
FAIL, CHECKED = [], 0
IDEO, LOWLINE = chr(0x3000), chr(0xFF3F)
STYLE_NEEDLE, SRC_NEEDLE, EN_NEEDLE = "ZqExactStyle", "Vorstrekking", "Undertaking"
EXACT = '<w:spacing w:line="240" w:lineRule="exact"/>'
AUTO = '<w:spacing w:line="240" w:lineRule="auto"/>'


def styles(default_exact=False, doc_defaults="", normal_rpr=""):
    dflt = (f"<w:pPr>{EXACT}</w:pPr>" if default_exact else "") + normal_rpr
    dd = f"<w:docDefaults>{doc_defaults}</w:docDefaults>" if doc_defaults else ""
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="{W}">{dd}'
            f'<w:style w:type="paragraph" w:default="1" w:styleId="Normal">{dflt}</w:style>'
            f'<w:style w:type="paragraph" w:styleId="{STYLE_NEEDLE}"><w:basedOn w:val="Normal"/>'
            f'<w:pPr>{EXACT}</w:pPr></w:style>'
            f'<w:style w:type="paragraph" w:styleId="ChildOfExact"><w:basedOn w:val="{STYLE_NEEDLE}"/></w:style>'
            '</w:styles>')


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def r(text, sz=None):
    rpr = f'<w:rPr><w:sz w:val="{sz}"/></w:rPr>' if sz else ""
    return f'<w:r>{rpr}<w:t xml:space="preserve">{text}</w:t></w:r>'


def p(*runs, style=None, spacing=None):
    inner = (f'<w:pStyle w:val="{style}"/>' if style else "") + (spacing or "")
    return "<w:p>" + (f"<w:pPr>{inner}</w:pPr>" if inner else "") + "".join(runs) + "</w:p>"


def doc(paras):
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:document xmlns:w="{W}"><w:body>{"".join(paras)}</w:body></w:document>')


def text_of(par):
    return "".join(re.findall(r'<w:t xml:space="preserve">([^<]*)</w:t>', par))


def write_docx(path, paras, sty):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", doc(paras))
        z.writestr("word/styles.xml", sty)


def case(name, pairs, strict=False, original=True, script=None, extra_src=(), notes=None, default_exact=False,
         doc_defaults="", normal_rpr=""):
    """pairs: [(source paragraph, delivered paragraph)], one notes entry each - its text the source's, its en the
    delivery's. extra_src: paragraphs on the source side only."""
    d = TMP / name
    d.mkdir(parents=True, exist_ok=True)
    if notes is None:
        notes = [{"idx": i, "text": text_of(s), "en": text_of(t)} for i, (s, t) in enumerate(pairs)]
    (d / "paragraphs.json").write_bytes(json.dumps(notes).encode("utf-8"))
    sty = styles(default_exact, doc_defaults, normal_rpr)
    write_docx(d / "orig.docx", [s for s, _ in pairs] + list(extra_src), sty)
    write_docx(d / "delivered.docx", [t for _, t in pairs], sty)
    cmd = ["uv", "run", "--with", "lxml", "python", str(script or SCRIPT), str(d / "paragraphs.json"),
           "--delivered", str(d / "delivered.docx"), "--report-json", str(d / "r.json")]
    if original:
        cmd += ["--original", str(d / "orig.docx")]
    if strict:
        cmd.append("--strict")
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV,
                         cwd=str(ROOT))
    rep = json.loads((d / "r.json").read_text(encoding="utf-8")) if (d / "r.json").is_file() else None
    return res, rep


def lay(rep):
    return sorted((f["idx"], f["shape"], f["declared_len"], f["delivered_len"], f["blocking"])
                  for f in (rep or {}).get("findings") or [] if f.get("class") == "layout")


def summary(rep):
    return (rep or {}).get("layout") or {}


print("=" * 88)
print(f"SUB-STEP 18.3 - the layout arm, on invented documents  [{SCRIPT.parent.parent.name}]")
print("=" * 88)

print("\n1  width-char: full-width padding whose width the delivery lost")
res, rep = case("width", [
    (p(r("Naam" + IDEO * 3 + "Titel")), p(r("Name   Title"))),
    (p(r("Datum" + LOWLINE * 4)), p(r("Date" + LOWLINE * 3))),
    (p(r("Plaats   Handtekening")), p(r("Place   Signature"))),
    (p(r("Getuige" + IDEO * 2 + "Adres")), p(r("Witness" + IDEO * 2 + "Address"))),
])
ok("the arm ran and found the two paragraphs that lost width, blocking, counts given",
   lay(rep) == [(0, "width-char", 3, 0, True), (1, "width-char", 4, 3, True)],
   f"{lay(rep)} {summary(rep)} {(res.stderr or '')[-300:]}")
ok("the twin - a source padding already ASCII - is silent at idx 2", not [f for f in lay(rep) if f[0] == 2])
ok("full-width padding kept is silent at idx 3", not [f for f in lay(rep) if f[0] == 3])
ok("three padded source paragraphs counted", summary(rep).get("padded") == 3, str(summary(rep)))

print("\n2  exact-clip: a larger run in a paragraph whose line height is exact")
res, rep = case("exact", [
    (p(r("Een", 20), spacing=EXACT), p(r("One", 28), spacing=EXACT)),
    (p(r("Twee", 20), style=STYLE_NEEDLE), p(r("Two", 24), style=STYLE_NEEDLE)),
    (p(r("Drie", 20), style="ChildOfExact"), p(r("Three", 22), style="ChildOfExact")),
    (p(r("Vier", 20), spacing=EXACT), p(r("Four", 20), spacing=EXACT)),
    (p(r("Vijf", 24), spacing=EXACT), p(r("Five", 20), spacing=EXACT)),
    (p(r("Zes", 20), spacing=AUTO), p(r("Six", 28), spacing=AUTO)),
    (p(r("Zeven", 20)), p(r("Seven", 28))),
    (p(r("Acht", 20), style=STYLE_NEEDLE, spacing=AUTO), p(r("Eight", 28), style=STYLE_NEEDLE, spacing=AUTO)),
    (p(r("Negen"), spacing=EXACT), p(r("Nine"), spacing=EXACT)),
])
ok("own spacing, style, and style's parent each found, blocking, sizes given",
   lay(rep) == [(0, "exact-clip", 20, 28, True), (1, "exact-clip", 20, 24, True), (2, "exact-clip", 20, 22, True)],
   f"{lay(rep)} {summary(rep)} {(res.stderr or '')[-300:]}")
ok("the same size, a smaller size, an auto line, no style, an own override, no direct size: all silent",
   not [f for f in lay(rep) if f[0] >= 3], str(lay(rep)))
ok("six paragraphs read as exact (idx 0-4 and 8)", summary(rep).get("exact") == 6, str(summary(rep)))
ok("a paragraph with no size on either side counted, not judged", summary(rep).get("exact_no_size") == 1,
   str(summary(rep)))
res, rep = case("exact-default", [(p(r("Tien", 20)), p(r("Ten", 26))),
                                  (p(r("Elf", 20), style="NoSuchStyle"), p(r("Eleven", 26), style="NoSuchStyle"))],
                default_exact=True)
ok("exact by the DEFAULT paragraph style, and by it where the named style is missing: found",
   lay(rep) == [(0, "exact-clip", 20, 26, True), (1, "exact-clip", 20, 26, True)], str(lay(rep)))
res, rep = case("exact-docdefaults", [(p(r("Twaalf", 20)), p(r("Twelve", 26)))],
                doc_defaults=f"<w:pPrDefault><w:pPr>{EXACT}</w:pPr></w:pPrDefault>")
ok("exact by the DOCUMENT DEFAULTS: found", lay(rep) == [(0, "exact-clip", 20, 26, True)], str(lay(rep)))
res, rep = case("exact-inherited", [(p(r("Dertien"), spacing=EXACT), p(r("Thirteen", 28), spacing=EXACT)),
                                    (p(r("Veertien"), spacing=EXACT), p(r("Fourteen", 20), spacing=EXACT)),
                                    (p(r("Vijftien"), spacing=EXACT), p(r("Fifteen", 28), spacing=EXACT))],
                normal_rpr='<w:rPr><w:sz w:val="20"/></w:rPr>',
                doc_defaults='<w:rPrDefault><w:rPr><w:sz w:val="24"/></w:rPr></w:rPrDefault>')
ok("A12's shape - a direct size written over a size the source took from its style: found against the style's",
   lay(rep) == [(0, "exact-clip", 20, 28, True), (2, "exact-clip", 20, 28, True)], str(lay(rep)))
ok("...and the same size written directly is silent", not [f for f in lay(rep) if f[0] == 1], str(lay(rep)))
res, rep = case("exact-docdefault-size", [(p(r("Zestien"), spacing=EXACT), p(r("Sixteen", 28), spacing=EXACT))],
                doc_defaults='<w:rPrDefault><w:rPr><w:sz w:val="24"/></w:rPr></w:rPrDefault>')
ok("a source size from the document defaults: found against it", lay(rep) == [(0, "exact-clip", 24, 28, True)],
   str(lay(rep)))

print("\n3  blocking, and nothing else moved")
res, rep = case("strict-layout", [(p(r("Naam" + IDEO + "Titel")), p(r("Name Title")))], strict=True)
ok("--strict exits 1 on a layout finding alone", res.returncode == 1 and len(lay(rep)) == 1,
   f"rc {res.returncode} {lay(rep)}")
ok("...and the report counts it blocking", (rep or {}).get("blocking") == 1, str((rep or {}).get("blocking")))
res, rep = case("strict-clean", [(p(r("Naam Titel")), p(r("Name Title")))], strict=True)
ok("no device: no layout finding, --strict exits 0", res.returncode == 0 and lay(rep) == [],
   f"rc {res.returncode} {lay(rep)}")

print("\n4  paired as the text arm pairs: one text, two source paragraphs measuring differently")
res, rep = case("ambiguous", [(p(r("Naam" + IDEO + "Titel")), p(r("Name Title")))],
                extra_src=[p(r("Naam" + IDEO * 2 + "Titel"))],
                notes=[{"idx": 0, "text": "Naam" + IDEO + "Titel", "en": "Name Title"}])
ok("a lone pairing still judged", lay(rep) == [(0, "width-char", 1, 0, True)], str(lay(rep)))
same = "Kop" + IDEO + "tekst"
res, rep = case("ambiguous2", [(p(r(same)), p(r("Head text")))], extra_src=[p(r(same, 20))],
                notes=[{"idx": 0, "text": same, "en": "Head text"}])
ok("two source paragraphs with one text, alike in padding: judged", lay(rep) == [(0, "width-char", 1, 0, True)],
   str(lay(rep)))
res, rep = case("ambiguous3", [(p(r(same, 20), spacing=EXACT), p(r("Head text", 28), spacing=EXACT))],
                extra_src=[p(r(same, 20))], notes=[{"idx": 0, "text": same, "en": "Head text"}])
ok("one text, one exact and one not: never judged as exact-clip",
   [f for f in lay(rep) if f[1] == "exact-clip"] == [], str(lay(rep)))
ok("...and counted as ambiguous", summary(rep).get("ambiguous_exact") == 1, str(summary(rep)))

print("\n4b a run belongs to its NEAREST paragraph - a text box's runs are the text box's")
box = ('<w:r><w:pict><v:shape xmlns:v="urn:schemas-microsoft-com:vml"><v:textbox><w:txbxContent>'
       + "{}" + "</w:txbxContent></v:textbox></v:shape></w:pict></w:r>")
res, rep = case("textbox", [(p(r("Buiten"), box.format(p(r("Doos" + IDEO + "rand")))),
                             p(r("Outside"), box.format(p(r("Box edge")))))],
                notes=[{"idx": 0, "text": "BuitenDoos" + IDEO + "rand", "en": "OutsideBox edge"},
                       {"idx": 1, "text": "Doos" + IDEO + "rand", "en": "Box edge"}])
ok("the text box's lost padding is found at ITS paragraph, idx 1, the outer paragraph silent",
   lay(rep) == [(1, "width-char", 1, 0, True)], f"{lay(rep)} {summary(rep)}")

print("\n5  NOT RUN, and said, with no original")
res, rep = case("no-original", [(p(r("Naam" + IDEO + "Titel")), p(r("Name Title")))], original=False, strict=True)
ok("no layout finding, the arm says why", lay(rep) == [] and summary(rep).get("ran") is False
   and "no original" in (summary(rep).get("why") or ""), f"{lay(rep)} {summary(rep)}")
ok("...and the exit code is the text arm's alone (0)", res.returncode == 0, f"rc {res.returncode}")

print("\n6  short-tail is NOT BUILT, and the report says so")
res, rep = case("short-tail", [(p(r("Naam" + IDEO + "Titel")), p(r("Name Title")))])
ok("the summary declares short-tail not built", "NOT BUILT" in str(summary(rep).get("short_tail")),
   str(summary(rep)))
ok("...and the printed line says so", "short-tail NOT BUILT" in res.stdout, res.stdout[-300:])

print("\n7  repack's repair text names the class, in both trees")
for tree in ("uk", "us"):
    t = (ROOT / tree / "scripts" / "repack_docx.py").read_text(encoding="utf-8")
    a = t.find("_DELIVERED_REPAIRS = (")
    b = t.find("\n)\n", a)
    block = t[a:b] if 0 <= a < b else ""
    ok(f"{tree}: a ('layout',) entry naming width-char and exact-clip",
       "(('layout',)," in block and "width-char" in block and "exact-clip" in block)

print("\n8  nothing printed or reported is text or a style id")
res, rep = case("needles", [(p(r(SRC_NEEDLE + IDEO + "een", 20), style=STYLE_NEEDLE),
                             p(r(EN_NEEDLE + " one", 28), style=STYLE_NEEDLE))])
blob = res.stdout + res.stderr + json.dumps([f for f in (rep or {}).get("findings") or []]) + json.dumps(summary(rep))
ok("the planted control: both shapes found here", sorted(f[1] for f in lay(rep)) == ["exact-clip", "width-char"],
   str(lay(rep)))
ok("no word of the source or the English, no style id",
   not any(n in blob for n in (SRC_NEEDLE, EN_NEEDLE, STYLE_NEEDLE)),
   str([n for n in (SRC_NEEDLE, EN_NEEDLE, STYLE_NEEDLE) if n in blob]))

print("\n9  the arm's block is byte-identical in both trees")
blocks = []
for tree in ("uk", "us"):
    t = (ROOT / tree / "scripts" / "validate_apply.py").read_bytes().decode("utf-8")
    a, b = t.find("# THE LAYOUT ARM"), t.find("def check_delivered(")
    blocks.append(t[a:b] if 0 <= a < b else None)
ok("uk and us carry the same layout arm", blocks[0] is not None and blocks[0] == blocks[1], "missing or different")

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 88)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
print("=" * 88)
sys.exit(1 if FAIL else 0)
