"""test_edge_tabs.py - phase 3, sub-step 3.15, registers F50 and A28: the delivered tabs stand where the source's
stand, whether the operator authors the ones at a paragraph's ends or not, and on a tracked-change paragraph too.

ON AN INVENTED DOCUMENT ONLY, through the tree's own extraction, apply and read receipt. Each shape is read back as its
text with a | at each rendered tab, and compared with the source's own, the English in place of the words:

  1  a leading tab in a run of its own, and in the text's own run: one tab, authored or not
  2  a trailing tab in a run of its own, and in the text's own run: one tab, authored or not
  3  a signature row, tabs at both ends and between: every tab once, all authored, or only the one between
  4  an edge the source leaves bare: a tab authored there is written, as before
  5  a declared bold word keeps its place when an authored edge tab before it is dropped
  6  a tracked-change paragraph, its tab in a run of its own inside kept text: one tab, between the two parts
  7  the same at a paragraph's start, and between kept text and an insertion
  8  no delivered text holds a tab character

RED FIRST: against main's scripts (--scripts <folder>) arms 1, 2, 3, 6, 7 and 8 each fail in part.

    uv run --with lxml python tests/test_edge_tabs.py
    uv run --with lxml python tests/test_edge_tabs.py --variant us
    uv run --with lxml python tests/test_edge_tabs.py --scripts <folder>   # e.g. main's uk/scripts, for RED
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
from lxml import etree  # noqa: E402
import make_fixtures as MF  # noqa: E402
from read_receipt import file_receipt  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="s315-tabs-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
ZW = chr(0x200B)
FAIL, CHECKED, N = [], 0, [0]


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def q(tag):
    return f"{{{W}}}{tag}"


def r(s):
    return f'<w:r><w:t xml:space="preserve">{s}</w:t></w:r>'


def tc(tag, s):
    N[0] += 1
    body = r(s) if tag == "ins" else f'<w:r><w:delText xml:space="preserve">{s}</w:delText></w:r>'
    return f'<w:{tag} w:id="{N[0]}" w:author="A" w:date="2020-01-01T00:00:00Z">{body}</w:{tag}>'


def run(script, *argv):
    p = subprocess.run(["uv", "run", "--with", "lxml", "python", str(script), *map(str, argv)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=ENV, timeout=900)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


TAB = "<w:r><w:tab/></w:r>"
T = chr(9)


def rt(*parts):
    """One run holding text pieces and tabs, `T` a tab."""
    return "<w:r>" + "".join("<w:tab/>" if x == T else f'<w:t xml:space="preserve">{x}</w:t>' for x in parts) + "</w:r>"


# (arm, label, source XML, english - or, on a tracked-change paragraph, a list of its segments' - wanted)
ROWS = [
    ("1", "a lead tab of its own, authored", TAB + r("Naam een"), T + "Name one", "|Name one"),
    ("1", "a lead tab of its own, not authored", TAB + r("Naam twee"), "Name two", "|Name two"),
    ("1", "a lead tab in the text's run, authored", rt(T, "Naam drie"), T + "Name three", "|Name three"),
    ("1", "a lead tab in the text's run, not authored", rt(T, "Naam vier"), "Name four", "|Name four"),
    ("2", "a trailing tab of its own, authored", r("Plaats een") + TAB, "Place one" + T, "Place one|"),
    ("2", "a trailing tab in the text's run, authored", rt("Plaats twee", T), "Place two" + T, "Place two|"),
    ("2", "a trailing tab in the text's run, not authored", rt("Plaats drie", T), "Place three", "Place three|"),
    ("3", "a signature row, every tab authored", TAB + r("Koper") + TAB + TAB + r("Huurder") + TAB,
     T + "Buyer" + T + T + "Tenant" + T, "|Buyer||Tenant|"),
    ("3", "a signature row, the ones between authored", TAB + r("Verkoper") + TAB + r("Buurman") + TAB,
     "Seller" + T + "Neighbour", "|Seller|Neighbour|"),
    ("4", "no lead tab in the source, one authored", r("Los woord"), T + "Loose word", "|Loose word"),
    ("5", "a bold word after a dropped tab", TAB + r("Vet woord"), T + "Bold word", "|Bold word"),
    ("6", "tracked, a tab inside kept text", r("1.") + TAB + r("De huurder") + tc("ins", " betaalt"),
     ["1." + T + "The tenant", " pays"], "1.|The tenant pays"),
    ("7", "tracked, a tab at the start", TAB + r("Het dak") + tc("ins", " blijft"), [T + "The roof", " stays"],
     "|The roof stays"),
    ("7", "tracked, a tab before an insertion", r("Naam:") + TAB + tc("ins", "Voorbeeld"), ["Name:" + T, "Example"],
     "Name:|Example"),
]
print("=" * 96)
print(f"SUB-STEP 3.15 - tabs at the edges and on tracked paragraphs (registers F50, A28)  [{args.variant}]"
      + (f"  scripts: {args.scripts}" if args.scripts else ""))
print("=" * 96)
src = TMP / "src.docx"
MF.docx(src, "".join(f"<w:p>{x}</w:p>" for _a, _l, x, _e, _w in ROWS),
        extra_parts={"word/_rels/document.xml.rels": MF.STYLE_LINK_RELS})
np = TMP / "paragraphs.json"
rc, said = run(ROOT / args.variant / "scripts" / "extract_paragraphs.py", src, np)
ok("extraction wrote the notes", np.is_file(), said[-900:])
notes = json.loads(np.read_text(encoding="utf-8"))
for e, (_a, label, _x, en, _w) in zip(notes, ROWS):
    if isinstance(en, list):
        e["en_segments"] = [{"type": s["type"], "en": x} for s, x in zip(e["tc_segments"], en, strict=True)]
        en = "".join(en)
    e["en"] = en
    if "bold word" in label:
        e["en_runs"] = [{"start": 0, "end": 5, "bold": True, "italic": False},
                        {"start": 5, "end": len(en), "bold": False, "italic": False}]
np.write_bytes(json.dumps(notes, ensure_ascii=False, indent=1).encode("utf-8"))
file_receipt(np, ROOT / args.variant)
out = TMP / "out.xml"
rc, said = run(SCRIPTS / "apply_translations_textmatch.py", src, np, out)
ok("apply delivered the document", rc == 0 and out.is_file(), said[-900:])
P = list(etree.parse(str(out)).getroot().iter(q("p")))
for p, (arm, label, _x, _e, want) in zip(P, ROWS):
    got = "".join("|" if el.tag == q("tab") else (el.text or "").replace(ZW, "") for el in p.iter(q("t"), q("tab")))
    ok(f"{arm}  {label}", got == want, repr(got))
bold = "".join(t.text or "" for rr in P[10].iter(q("r")) if rr.find(f"{q('rPr')}/{q('b')}") is not None
               and rr.find(f"{q('rPr')}/{q('b')}").get(q("val")) != "0" for t in rr.iter(q("t")))
ok("5  ...and the bold is on that word", bold == "Bold", repr(bold))
ok("8  no text holds a tab character", not [1 for p in P for t in p.iter(q("t"), q("delText")) if T in (t.text or "")])

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for x in FAIL:
    print(f"    XX  {x}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
