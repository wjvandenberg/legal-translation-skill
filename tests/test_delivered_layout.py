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
  6  short-tail (register D2), declared in 18.3, is built at 18.4 as a counted shape and the report says so
  7  repack's repair text names the class, in both trees
  8  nothing printed or reported is a word of text or a style id
  9  the arm's block, and repack's look-at block, are byte-identical in both trees

SUB-STEP 18.4 adds the render-only shapes - COUNTED, NEVER BLOCKING (ruling `render-only`), each naming the paragraph
a reader must look at - each found and its twins silent, and every count conserved:
 10  tab-position (D1): leading tabs with no stop in force; a stop of its own (D01's shape) or a style's is silent
 11  empty-run (D5): two or more empty body paragraphs; one, or any page or section break beside them, is silent
 12  cantsplit-table (D3): named at the first declared paragraph across its unsplittable rows (Q5, Q7)
 13  short-tail (D2): a justified paragraph whose break-ended pieces changed; equal pieces, kept and counted
 14  repack: the look-at block for the delivery notes' item 3, printed after the write; nothing with none or on a
     refusal; a rule 5b entry naming a counted finding is stale

PHASE 3, SUB-STEP 3.24 adds two more render-only shapes, counted and never blocking like the rest:
 15  tab-column (register D7): the English before a tab is wider or narrower by enough to send the text after it to
     another stop; a label that still fits, one held by a far stop, and one the operator re-tabbed are silent
 16  keep-chain (register D3): a block of paragraphs each kept with the next, which moves whole to a new page

Each check runs with this suite's own interpreter, which the commands below start with lxml.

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
    """The paragraph's text as extraction reads it: a manual line break is a newline, a page break nothing."""
    return "".join(m.group(1) if m.group(1) is not None else "\n"
                   for m in re.finditer(r'<w:t xml:space="preserve">([^<]*)</w:t>|<w:br/>', par))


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
    cmd = [sys.executable, str(script or SCRIPT), str(d / "paragraphs.json"),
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

print("\n6  short-tail is built at 18.4 as a COUNTED shape (section 11), and the report says so")
res, rep = case("short-tail", [(p(r("Naam" + IDEO + "Titel")), p(r("Name Title")))])
ok("the summary says short-tail is counted, never blocking", "counted, never blocking"
   in str(summary(rep).get("short_tail")), str(summary(rep)))
ok("...and the printed line carries the render-only shapes", "render-only (sub-step 18.4)" in res.stdout
   and "short-tail 0/0/0/0/0" in res.stdout, res.stdout[-400:])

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
looks = []
for tree in ("uk", "us"):
    t = (ROOT / tree / "scripts" / "repack_docx.py").read_bytes().decode("utf-8")
    a, b = t.find("def _look_at("), t.find("_ACCEPTED_FILE = ")
    looks.append(t[a:b] if 0 <= a < b else None)
ok("uk and us carry the same look-at block in repack", looks[0] is not None and looks[0] == looks[1],
   "missing or different")

# ======================================================================================================
# SUB-STEP 18.4 - the render-only shapes: COUNTED, NEVER BLOCKING, each naming the paragraph to look at.
# ======================================================================================================
TAB = "<w:r><w:tab/></w:r>"
EMPTY = "<w:p/>"


def tp(*runs, tabs=None, style=None, jc=None, extra=""):
    """A paragraph with optional pStyle, own tab stops (a list of (val, pos)) and alignment."""
    inner = (f'<w:pStyle w:val="{style}"/>' if style else "") + extra
    if tabs is not None:
        inner += "<w:tabs>" + "".join(f'<w:tab w:val="{v}" w:pos="{pos}"/>' for v, pos in tabs) + "</w:tabs>"
    if jc:
        inner += f'<w:jc w:val="{jc}"/>'
    return "<w:p>" + (f"<w:pPr>{inner}</w:pPr>" if inner else "") + "".join(runs) + "</w:p>"


def blocks_case(name, blocks, notes, sty_extra="", doc_defaults="", strict=False, script=None):
    """blocks: [(source body element, delivered body element)] in order; notes given whole."""
    d = TMP / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "paragraphs.json").write_bytes(json.dumps(notes).encode("utf-8"))
    sty = styles(doc_defaults=doc_defaults).replace("</w:styles>", sty_extra + "</w:styles>")
    write_docx(d / "orig.docx", [s for s, _ in blocks], sty)
    write_docx(d / "delivered.docx", [t for _, t in blocks], sty)
    cmd = [sys.executable, str(script or SCRIPT), str(d / "paragraphs.json"),
           "--delivered", str(d / "delivered.docx"), "--original", str(d / "orig.docx"),
           "--report-json", str(d / "r.json")] + (["--strict"] if strict else [])
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV,
                         cwd=str(ROOT))
    rep = json.loads((d / "r.json").read_text(encoding="utf-8")) if (d / "r.json").is_file() else None
    return d, res, rep


def notes_for(blocks):
    """One notes entry per source paragraph with text, in document order, idx = its position here."""
    out = []
    for s, t in blocks:
        sp = re.findall(r"<w:p>.*?</w:p>|<w:p/>", s) if s.startswith("<w:tbl") else [s]
        dp = re.findall(r"<w:p>.*?</w:p>|<w:p/>", t) if t.startswith("<w:tbl") else [t]
        for a, b in zip(sp, dp):
            if text_of(a).strip():
                out.append({"idx": len(out), "text": text_of(a), "en": text_of(b)})
    return out


def ro(rep, shape=None):
    """The render-only findings: (idx, shape, declared, delivered, blocking, ruling)."""
    return sorted((f["idx"], f["shape"], f["declared_len"], f["delivered_len"], f["blocking"], f["ruling"])
                  for f in (rep or {}).get("findings") or []
                  if f.get("class") == "layout" and f.get("ruling") == "render-only"
                  and (shape is None or f["shape"] == shape))


def tally(rep, shape):
    return (summary(rep).get("render_only") or {}).get(shape) or {}


TAB_STYLES = ('<w:style w:type="paragraph" w:styleId="TabbedStyle"><w:basedOn w:val="Normal"/>'
              '<w:pPr><w:tabs><w:tab w:val="left" w:pos="4320"/></w:tabs></w:pPr></w:style>'
              '<w:style w:type="paragraph" w:styleId="ClearedStyle"><w:basedOn w:val="TabbedStyle"/>'
              '<w:pPr><w:tabs><w:tab w:val="clear" w:pos="4320"/></w:tabs></w:pPr></w:style>'
              '<w:style w:type="paragraph" w:styleId="JustStyle"><w:basedOn w:val="Normal"/>'
              '<w:pPr><w:jc w:val="both"/></w:pPr></w:style>')

print("\n10 tab-position (register D1): leading tabs with no tab stop - counted, never blocking")
blocks = [
    (tp(TAB, r("Naam")), tp(TAB, r("Name"))),                                                   # 0 found
    (tp(TAB, TAB, r("Datum")), tp(TAB, TAB, r("Date"))),                                        # 1 found, 2
    (tp(TAB, r("Plaats"), tabs=[("left", 4320)]), tp(TAB, r("Place"), tabs=[("left", 4320)])),  # 2 own stop
    (tp(TAB, r("Getuige"), style="TabbedStyle"), tp(TAB, r("Witness"), style="TabbedStyle")),   # 3 style stop
    (tp(TAB, r("Adres"), style="ClearedStyle"), tp(TAB, r("Address"), style="ClearedStyle")),   # 4 cleared
    (tp(r("Functie"), TAB, r("Titel")), tp(r("Role"), TAB, r("Title"))),                        # 5 text first
    (tp(r("  "), TAB, r("Handtekening")), tp(r("  "), TAB, r("Signature"))),                    # 6 blank first
    (tp(r("Stempel"), tabs=[("clear", 2880)]), tp(r("Stamp"), tabs=[("clear", 2880)])),         # 7 no run tab
]
_d, res, rep = blocks_case("tabpos", blocks, notes_for(blocks), sty_extra=TAB_STYLES)
ok("found where no stop is in force - none, a cleared style stop, after blank text - each counted, render-only",
   ro(rep, "tab-position") == [(0, "tab-position", 1, 1, False, "render-only"),
                               (1, "tab-position", 2, 2, False, "render-only"),
                               (4, "tab-position", 1, 1, False, "render-only"),
                               (6, "tab-position", 1, 1, False, "render-only")],
   f"{ro(rep)} {summary(rep)} {(res.stderr or '')[-300:]}")
ok("D01's shape - a stop of its own - silent at idx 2; a style's stop silent at idx 3 (Q2)",
   not [f for f in ro(rep) if f[0] in (2, 3)], str(ro(rep)))
ok("text before the tab, and a pPr tab stop that is no rendered tab: silent at idx 5 and 7",
   not [f for f in ro(rep) if f[0] in (5, 7)], str(ro(rep)))
ok("conserved: 4 devices, 4 named", tally(rep, "tab-position") ==
   {"devices": 4, "named": 4, "not found": 0, "ambiguous": 0, "kept": 0}, str(tally(rep, "tab-position")))
ok("each note a fixed sentence naming what to check", all(
    f.get("note") == "text placed by leading tabs with no tab stop: check it still lines up"
    for f in rep["findings"] if f.get("shape") == "tab-position"), str(rep["findings"])[:300])
ok("never blocking: the report counts 0 blocking and 4 counted", rep.get("blocking") == 0
   and rep.get("counted") == 4, f"{rep.get('blocking')} {rep.get('counted')}")
_d, res, rep = blocks_case("tabpos-strict", blocks, notes_for(blocks), sty_extra=TAB_STYLES, strict=True)
ok("--strict exits 0 on render-only findings alone, and says PASSED", res.returncode == 0
   and "PASSED" in res.stdout, f"rc {res.returncode}")
nf = [{"idx": 0, "text": "Naam", "en": "Name"}]
twin = [(tp(TAB, r("Naam")), tp(TAB, r("Name"))), (tp(TAB, TAB, r("Naam")), tp(r("Elders")))]
_d, res, rep = blocks_case("tabpos-ambig", twin, nf + [{"idx": 1, "text": "Naam", "en": "Elders"}])
ok("one text, two source paragraphs with different leading tabs: ambiguous, never named",
   ro(rep) == [] and tally(rep, "tab-position").get("ambiguous") == 2, f"{ro(rep)} {tally(rep, 'tab-position')}")
lone = [(tp(TAB, r("Naam")), tp(TAB, r("Name"))), (tp(TAB, r("Zonder")), tp(TAB, r("Without")))]
_d, res, rep = blocks_case("tabpos-notfound", lone, nf)
ok("a device paragraph no declaration claims: counted not found, never named",
   ro(rep) == [(0, "tab-position", 1, 1, False, "render-only")]
   and tally(rep, "tab-position").get("not found") == 1, f"{ro(rep)} {tally(rep, 'tab-position')}")

print("\n11 empty-run (register D5): empty paragraphs standing in for a page break")
PB = '<w:r><w:br w:type="page"/></w:r>'
blocks = [(EMPTY, EMPTY), (EMPTY, EMPTY), (tp(r("Een")), tp(r("One"))),                         # found, 2
          (EMPTY, EMPTY), (tp(r("Twee")), tp(r("Two"))),                                         # one empty
          (EMPTY, EMPTY), (EMPTY, EMPTY), (EMPTY, EMPTY), (tp(r("Drie")), tp(r("Three"))),      # found, 3
          (tp(PB), tp(PB)), (EMPTY, EMPTY), (tp(r("Vier")), tp(r("Four"))),                     # break in run
          (tp(r("Vijf"), PB), tp(r("Five"), PB)), (EMPTY, EMPTY), (EMPTY, EMPTY),
          (tp(r("Zes")), tp(r("Six"))),                                                          # break before
          (EMPTY, EMPTY), (EMPTY, EMPTY),
          (tp(r("Zeven"), extra="<w:pageBreakBefore/>"), tp(r("Seven"), extra="<w:pageBreakBefore/>")),
          (tp(r("Tussen")), tp(r("Between"))),
          (EMPTY, EMPTY), (tp("<w:r><w:drawing/></w:r>"), tp("<w:r><w:drawing/></w:r>")),
          (tp(r("Acht")), tp(r("Eight"))),                                                       # a drawing
          (EMPTY, EMPTY), (tp(extra="<w:sectPr/>"), tp(extra="<w:sectPr/>")),
          (tp(r("Negen")), tp(r("Nine"))),                                                       # a section
          (EMPTY, EMPTY), (EMPTY, EMPTY),
          (tp(r("Tien"), extra='<w:pageBreakBefore w:val="0"/>'),
           tp(r("Ten"), extra='<w:pageBreakBefore w:val="0"/>')),                                # found, 2
          ]
notes = notes_for(blocks)
_d, res, rep = blocks_case("emptyrun", blocks, notes)
ix = {n["text"]: n["idx"] for n in notes}
ok("found after two and after three empties, and where a page break is switched off - counted, render-only",
   ro(rep, "empty-run") == [(ix["Een"], "empty-run", 2, 2, False, "render-only"),
                            (ix["Drie"], "empty-run", 3, 3, False, "render-only"),
                            (ix["Tien"], "empty-run", 2, 2, False, "render-only")],
   f"{ro(rep)} {notes} {(res.stderr or '')[-300:]}")
ok("silent after ONE empty, a page break in the run, before it or after it, a drawing, a section break",
   not [f for f in ro(rep, "empty-run") if f[0] in (ix["Twee"], ix["Vier"], ix["Zes"], ix["Zeven"],
                                                      ix["Acht"], ix["Negen"])], str(ro(rep)))
ok("conserved: 3 devices, 3 named", tally(rep, "empty-run") ==
   {"devices": 3, "named": 3, "not found": 0, "ambiguous": 0, "kept": 0}, str(tally(rep, "empty-run")))


def tbl(*rows):
    return "<w:tbl>" + "".join(rows) + "</w:tbl>"


def row(*cells, cant=None):
    trpr = f"<w:trPr>{cant}</w:trPr>" if cant else ""
    return "<w:tr>" + trpr + "".join("<w:tc>" + c + "</w:tc>" for c in cells) + "</w:tr>"


CANT, CANT_OFF = "<w:cantSplit/>", '<w:cantSplit w:val="0"/>'
blocks = [
    (tbl(row(tp(r("Kop"))), row(tp(r("Regel een")), cant=CANT), row(tp(r("Regel twee")), cant=CANT)),
     tbl(row(tp(r("Head"))), row(tp(r("Row one")), cant=CANT), row(tp(r("Row two")), cant=CANT))),
    (tbl(row(tp(r("Vrij")))), tbl(row(tp(r("Free"))))),
    (tbl(row(tp(r("Uit")), cant=CANT_OFF)), tbl(row(tp(r("Off")), cant=CANT_OFF))),
    (tbl(row(EMPTY + tp(r("Cel twee")), cant=CANT)), tbl(row(EMPTY + tp(r("Cell two")), cant=CANT))),
    (tbl(row(EMPTY, cant=CANT)), tbl(row(EMPTY, cant=CANT))),
    (tbl(row(tbl(row(tp(r("Binnen")), cant=CANT)) + EMPTY)),
     tbl(row(tbl(row(tp(r("Inside")), cant=CANT)) + EMPTY))),
    (tbl(row(EMPTY, cant=CANT), row(tp(r("Rij twee")), cant=CANT)),
     tbl(row(EMPTY, cant=CANT), row(tp(r("Row two")), cant=CANT))),
    (tbl(row(tp(r("Ongedeclareerd")) + tp(r("Gedeclareerd")), cant=CANT)),
     tbl(row(tp(r("Ongedeclareerd")) + tp(r("Declared")), cant=CANT))),
    (tp(r("Herhaald")), tp(r("Repeated"))),
    (tbl(row(tp(r("Herhaald")) + tp(r("Uniek")), cant=CANT)),
     tbl(row(tp(r("Repeated")) + tp(r("Unique")), cant=CANT))),
]
print("\n12 cantsplit-table (register D3): a table with a row that may not split across pages")
notes = [n for n in notes_for(blocks) if n["text"] != "Ongedeclareerd"]
_d, res, rep = blocks_case("cantsplit", blocks, notes)
ix = {n["text"]: n["idx"] for n in notes}
ok("named at the first DECLARED paragraph across its unsplittable rows, in row order, whose text names it alone "
   "(Q5, Q7) - past an empty first row, an undeclared paragraph and a repeated text - rows counted, render-only",
   ro(rep, "cantsplit-table") == sorted([(ix["Regel een"], "cantsplit-table", 2, 2, False, "render-only"),
                                         (ix["Cel twee"], "cantsplit-table", 1, 1, False, "render-only"),
                                         (ix["Binnen"], "cantsplit-table", 1, 1, False, "render-only"),
                                         (ix["Rij twee"], "cantsplit-table", 2, 2, False, "render-only"),
                                         (ix["Gedeclareerd"], "cantsplit-table", 1, 1, False, "render-only"),
                                         (ix["Uniek"], "cantsplit-table", 1, 1, False, "render-only")]),
   f"{ro(rep)} {notes} {(res.stderr or '')[-300:]}")
ok("silent on a table with no cantSplit row, and on a cantSplit switched off",
   not [f for f in ro(rep) if f[0] in (ix["Vrij"], ix["Uit"])], str(ro(rep)))
ok("a table whose rows hold no declared text: counted not found, never named; a nested table's row is its own",
   tally(rep, "cantsplit-table") == {"devices": 7, "named": 6, "not found": 1, "ambiguous": 0, "kept": 0},
   str(tally(rep, "cantsplit-table")))

print("\n13 short-tail (register D2): a justified line ended by a manual break whose pieces changed")
BR = "<w:r><w:br/></w:r>"
blocks = [
    (tp(r("Lange regel"), BR, r("Rest"), jc="both"), tp(r("A long line here"), BR, r("Rest"), jc="both")),
    (tp(r("Stijl"), BR, r("Rest"), style="JustStyle"), tp(r("Styled one"), BR, r("Rest"), style="JustStyle")),
    (tp(r("Abcd"), BR, r("Eind"), jc="both"), tp(r("Wxyz"), BR, r("End and more"), jc="both")),
    (tp(r("Geen breuk"), jc="both"), tp(r("No break at all"), jc="both")),
    (tp(r("Links"), BR, r("Rest"), jc="left"), tp(r("Left aligned"), BR, r("Rest"), jc="left")),
    (tp(r("Twee stukken"), BR, r("Rest"), jc="both"), tp(r("Two pieces Rest"), jc="both")),
    (tp(r("Pagina"), PB, r("Rest"), jc="both"), tp(r("Page break"), PB, r("Rest"), jc="both")),
    (tp(r("Verdeeld"), BR, r("Rest"), jc="distribute"), tp(r("Distributed"), BR, r("Rest"), jc="distribute")),
]
notes = notes_for(blocks)
_d, res, rep = blocks_case("shorttail", blocks, notes, sty_extra=TAB_STYLES)
ok("found by own jc, by a style's jc, where the break was lost, and on distribute - segments counted",
   ro(rep, "short-tail") == [(0, "short-tail", 1, 1, False, "render-only"),
                             (1, "short-tail", 1, 1, False, "render-only"),
                             (5, "short-tail", 1, 0, False, "render-only"),
                             (7, "short-tail", 1, 1, False, "render-only")],
   f"{ro(rep)} {(res.stderr or '')[-300:]}")
ok("silent: a break-ended piece of equal length (the tail may differ), no break, left-aligned, a page break",
   not [f for f in ro(rep) if f[0] in (2, 3, 4, 6)], str(ro(rep)))
ok("conserved: 5 devices, 4 named, 1 kept", tally(rep, "short-tail") ==
   {"devices": 5, "named": 4, "not found": 0, "ambiguous": 0, "kept": 1}, str(tally(rep, "short-tail")))
dd = blocks[:1]
_d, res, rep = blocks_case("shorttail-dd", [(tp(r("Lange regel"), BR, r("Rest")),
                                             tp(r("A long line here"), BR, r("Rest")))],
                           notes_for(dd), doc_defaults='<w:pPrDefault><w:pPr><w:jc w:val="both"/></w:pPr>'
                                                       '</w:pPrDefault>')
ok("justified by the DOCUMENT DEFAULTS: found", ro(rep, "short-tail") == [(0, "short-tail", 1, 1, False,
                                                                          "render-only")], str(ro(rep)))
two = [(tp(r("Zelfde"), BR, r("Rest"), jc="both"), tp(r("Same"), BR, r("Rest"), jc="both")),
       (tp(r("Zelfde"), BR, r("Rest"), jc="both"), tp(r("Sa"), TAB, r("me"), BR, r("Rest"), jc="both"))]
_d, res, rep = blocks_case("shorttail-ambig", two, [{"idx": 0, "text": "Zelfde\nRest", "en": "Same\nRest"},
                                                    {"idx": 1, "text": "Zelfde\nRest", "en": "Same\nRest"}])
ok("one delivered text on two paragraphs whose pieces measure differently: ambiguous, never named",
   ro(rep, "short-tail") == [] and tally(rep, "short-tail").get("ambiguous") == 2,
   f"{ro(rep)} {tally(rep, 'short-tail')}")

print("\n15 tab-column (register D7): a label that outgrew its tab stop, or fell short of it")
LONG, SHORT = "Kosten voor het onderhoud van het dak in", "Cost of repairing the roof in"
blocks = [
    (tp(r("Naam"), TAB, r("123")), tp(r("Full name of the witness"), TAB, r("123"))),             # 0 grew past
    (tp(r("Datum"), TAB, r("1 mei")), tp(r("Date"), TAB, r("1 May"))),                              # 1 still fits
    (tp(r(LONG), TAB, r("500")), tp(r(SHORT), TAB, r("500"))),                                      # 2 fell short
    (tp(r("Plaats"), TAB, r("Delft"), tabs=[("left", 4320)]),
     tp(r("Place where it was signed"), TAB, r("Delft"), tabs=[("left", 4320)])),                   # 3 a far stop
    (tp(r("Post " + LONG), TAB, r("700")), tp(r("Item " + SHORT), TAB, TAB, TAB, r("700"))),             # 4 re-tabbed
    (tp(r("Geen kolom")), tp(r("No column anywhere in this one"))),                                 # 5 no tab
    (tp(r("Handtekening"), TAB), tp(r("Signature of the authorised person"), TAB)),                 # 6 nothing after
    (tp(r("Adres"), TAB, r("Kade 1"), style="TabbedStyle"),
     tp(r("Address of the person"), TAB, r("Kade 1"), style="TabbedStyle")),                        # 7 a style's stop
    (tp(r("Totaal"), TAB, r("900"), tabs=[("right", 1000)]),
     tp(r("Total amount to be paid"), TAB, r("900"), tabs=[("right", 1000)])),                      # 8 past a right stop
]
_d, res, rep = blocks_case("tabcol", blocks, notes_for(blocks), sty_extra=TAB_STYLES)
ok("named where the English is wider or narrower across a stop - default, or its own - counted, render-only",
   [f[0] for f in ro(rep, "tab-column")] == [0, 2, 8] and all(f[4] is False for f in ro(rep, "tab-column")),
   f"{ro(rep)} {(res.stderr or '')[-300:]}")
ok("silent: a label that fits, a far stop of its own or a style's, one re-tabbed to its column, no text after",
   not [f for f in ro(rep, "tab-column") if f[0] in (1, 3, 4, 5, 6, 7)], str(ro(rep)))
ok("conserved: 7 devices, 3 named, 4 kept", tally(rep, "tab-column") ==
   {"devices": 7, "named": 3, "not found": 0, "ambiguous": 0, "kept": 4}, str(tally(rep, "tab-column")))
_d, res, rep = blocks_case("tabcol-strict", blocks, notes_for(blocks), sty_extra=TAB_STYLES, strict=True)
ok("--strict exits 0 on them", res.returncode == 0 and "PASSED" in res.stdout, f"rc {res.returncode}")

print("\n16 keep-chain (register D3): paragraphs each kept with the next, one unsplittable block")
KN, OFF = "<w:keepNext/>", '<w:keepNext w:val="0"/>'
KEEP_STYLE = ('<w:style w:type="paragraph" w:styleId="KeptStyle"><w:basedOn w:val="Normal"/><w:pPr>' + KN
              + '</w:pPr></w:style>')


def same_on_both(*words, **kw):
    return [(tp(r(w), **kw), tp(r("En " + w), **kw)) for w in words]


blocks = (same_on_both("Aap", "Beer", "Cavia", "Das", extra=KN) + same_on_both("Eend")
          + same_on_both("Fret", "Geit", "Haas", "Ibis", style="KeptStyle") + same_on_both("Kat", style="KeptStyle",
                                                                                              extra=OFF)
          + same_on_both("Kop", extra=KN) + same_on_both("Lam")
          + same_on_both("Mus", "Nerts", extra=KN) + same_on_both("Otter", extra="<w:pageBreakBefore/>" + KN)
          + same_on_both("Pad", extra=KN) + same_on_both("Raaf"))
notes = notes_for(blocks)
_d, res, rep = blocks_case("keepchain", blocks, notes, sty_extra=KEEP_STYLE)
ix = {n["text"]: n["idx"] for n in notes}
ok("named at its first paragraph, kept by its own setting or by its style, its length counted, render-only",
   ro(rep, "keep-chain") == [(ix["Aap"], "keep-chain", 4, 4, False, "render-only"),
                             (ix["Fret"], "keep-chain", 4, 4, False, "render-only")],
   f"{ro(rep)} {(res.stderr or '')[-300:]}")
ok("silent: a heading kept with its text, and a chain a page break cuts short",
   not [f for f in ro(rep, "keep-chain") if f[0] in (ix["Kop"], ix["Mus"], ix["Otter"])], str(ro(rep)))
ok("conserved: 2 devices, 2 named", tally(rep, "keep-chain") ==
   {"devices": 2, "named": 2, "not found": 0, "ambiguous": 0, "kept": 0}, str(tally(rep, "keep-chain")))

print("\n14 repack: the look-at block for the delivery notes' item 3 (V5)")
import contextlib  # noqa: E402
import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location("s184_repack_under_test", SCRIPT.parent / "repack_docx.py")
rpk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rpk)


def gate(d, accepted=None):
    acc = d / "accepted_consequences.json"
    if accepted is not None:
        acc.write_bytes(json.dumps({"accepted": accepted}).encode("utf-8"))
    elif acc.exists():
        acc.unlink()
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            got = rpk._delivered_gate(str(d / "orig.docx"), io.BytesIO((d / "delivered.docx").read_bytes()),
                                      str(d / "paragraphs.json"), str(SCRIPT.parent))
        return got, None, buf.getvalue()
    except Exception as exc:                        # noqa: BLE001 -- the TYPE is what is asserted
        return None, exc, buf.getvalue()


ACC = {"attempts": 1, "check": "the delivered check", "consequence": "an invented consequence",
       "where": "an invented place", "reader must": "check an invented thing"}
d, _res, _rep = blocks_case("repack-look", [(tp(TAB, r("Naam")), tp(TAB, r("Name"))),
                                            (tp(r("Datum ")), tp(r("Date")))],
                            [{"idx": 0, "text": "Naam", "en": "Name"}, {"idx": 1, "text": "Datum ", "en": "Date "}])
ok("the fixture carries a COUNTED finding of another class beside the layout one",
   (_rep or {}).get("counted") == 2 and (_rep or {}).get("blocking") == 0,
   f"{(_rep or {}).get('counted')} {(_rep or {}).get('blocking')} {(_rep or {}).get('findings')}")
got, exc, out = gate(d)
ok("a clean delivery with a counted finding returns the block, headed for item 3, the layout finding alone",
   exc is None and got and "PAGES TO LOOK AT" in got[0] and "item 3" in got[0]
   and any("idx=0  tab-position: text placed by leading tabs" in g for g in got)
   and not any("idx=1" in g for g in got) and got[-1] == "[repack] pages to look at: 1", f"{exc!r} {got}")
ok("...and the gate itself printed no block - repack prints it after the write", "PAGES TO LOOK AT" not in out)
d0, _res, _rep = blocks_case("repack-none", [(tp(r("Naam")), tp(r("Name")))],
                             [{"idx": 0, "text": "Naam", "en": "Name"}])
got, exc, out = gate(d0)
ok("with none, nothing: the gate returns an empty list", exc is None and got == [], f"{exc!r} {got}")
got, exc, out = gate(d, [dict(ACC, idx=0, **{"class": "layout", "shape": "tab-position"})])
ok("a rule 5b entry naming a counted finding is STALE and refused", isinstance(exc, RuntimeError)
   and "STALE" in str(exc) and "PAGES TO LOOK AT" not in str(exc) + out, repr(exc)[:300])
db, _res, _rep = blocks_case("repack-block", [(tp(TAB, r("Naam")), tp(TAB, r("Name"))),
                                              (tp(r("Kop" + IDEO + "tekst")), tp(r("Head text")))],
                             [{"idx": 0, "text": "Naam", "en": "Name"},
                              {"idx": 1, "text": "Kop" + IDEO + "tekst", "en": "Head text"}])
got, exc, out = gate(db)
ok("a refusal - a blocking width-char beside a counted finding - prints nothing new",
   isinstance(exc, RuntimeError) and "layout/width-char" in str(exc)
   and "PAGES TO LOOK AT" not in str(exc) + out and "tab-position" not in str(exc), repr(exc)[:300])
got, exc, out = gate(db, [dict(ACC, idx=1, **{"class": "layout", "shape": "width-char"})])
ok("every blocking finding accepted under rule 5b: the block is returned for the counted one",
   exc is None and got and any("idx=0  tab-position" in g for g in got)
   and not any("width-char" in g for g in got), f"{exc!r} {got}")
src = (SCRIPT.parent / "repack_docx.py").read_bytes().decode("utf-8")
body = src[src.find("def repack("):]
ok("repack prints the block AFTER the write, never before it", 0 < body.find('print(f"Repacked: {output_docx}")')
   < body.find("for line in look_at or ():") and body.find("look_at = _delivered_gate(") > 0)
for tree in ("uk", "us"):
    t = (ROOT / tree / "scripts" / "repack_docx.py").read_text(encoding="utf-8")
    a = t.find("_DELIVERED_REPAIRS = (")
    blk = t[a:t.find("\n)\n", a)]
    ok(f"{tree}: _DELIVERED_REPAIRS names no render-only shape - a counted finding asks no repair",
       not any(s in blk for s in ("tab-position", "empty-run", "cantsplit-table", "short-tail",
                                        "tab-column", "keep-chain")))

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 88)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
print("=" * 88)
sys.exit(1 if FAIL else 0)
