"""test_space_fidelity.py - phase 3, sub-step 3.10, registers A26, A27 and A30: apply adds no space the English did not
declare, drops no anchor with a space-only change, and keeps the look of a pair it folds.

ON AN INVENTED DOCUMENT ONLY, through the tree's own extraction, apply and post_process --fix, read back in both
readings, ACCEPT and REJECT, each compared with the declared one, character for character:

  1  an inserted space standing alone, beside a deletion and after kept text: where it was, still an insertion
  2  an insertion of several wrappers whose last holds only a space: one space, not two
  3  kept text whose last source run gets no English: one space, not two
  4  a source run that begins with a space where the English begins with a full stop: no space before it, and kept text
     before a full stop gets none either - but a struck full stop before a kept word leaves that word its space
  5  space-only changes holding a comment's marks and a bookmark: every mark delivered (A27)
  6  a deletion and an insertion of the same English: one plain run with the inserted run's highlight and size, the
     words beside it not glued (A30); a pair holding a bookmark is folded too, the bookmark kept
  7  a space authored inside a zero-width space at the edge of a change is the only one delivered (register A33);
     where the English has none there, the source's is still put back

RED FIRST: against main's scripts (--scripts <folder>) arms 1 to 6 each fail in part; against that of 2026-12-16, arm 7.

    uv run --with lxml python tests/test_space_fidelity.py
    uv run --with lxml python tests/test_space_fidelity.py --variant us
    uv run --with lxml python tests/test_space_fidelity.py --scripts <folder>   # e.g. main's uk/scripts, for RED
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

TMP = Path(tempfile.mkdtemp(prefix="s310-space-"))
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


def readings(par):
    acc, rej = [], []
    for el in par.iter(q("t"), q("delText")):
        up = {a.tag for a in el.iterancestors()}
        if q("del") not in up:
            acc.append(el.text or "")
        if q("ins") not in up:
            rej.append(el.text or "")
    return "".join(acc).replace(ZW, ""), "".join(rej).replace(ZW, "")


HL = '<w:rPr><w:sz w:val="30"/><w:highlight w:val="yellow"/></w:rPr>'
MARKS = ('<w:commentRangeEnd w:id="1"/>'
         '<w:r><w:commentReference w:id="1"/></w:r><w:bookmarkStart w:id="7" w:name="mark"/><w:bookmarkEnd w:id="7"/>')
COMMENTS = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:comments xmlns:w="{W}"><w:comment w:id="1" '
            'w:author="A"><w:p><w:r><w:t>Note</w:t></w:r></w:p></w:comment></w:comments>')


def wrap(tag, runs, extra=""):
    """One tracked change holding several runs, each (text, run properties)."""
    N[0] += 1
    t = "t" if tag == "ins" else "delText"
    body = "".join(f'<w:r>{rp}<w:{t} xml:space="preserve">{s}</w:{t}></w:r>' for s, rp in runs)
    return f'<w:{tag} w:id="{N[0]}" w:author="A" w:date="2020-01-01T00:00:00Z">{body}{extra}</w:{tag}>'


# (arm, label, [(type, source XML, english), ...])
PARAS = [
    ("1", "an inserted space after a deletion", [("regular", r("Ruimte 4"), "Unit 4"), ("del", tc("del", ","), ","),
        ("ins", tc("ins", " "), " "), ("regular", r("(b) is droog."), "(b) is dry.")]),
    ("1", "an inserted space after kept text", [("regular", r("Ruimte 5"), "Unit 5"), ("ins", tc("ins", " "), " "),
        ("regular", r("(c) is nat."), "(c) is wet.")]),
    ("2", "a many-wrapper insertion ending in a space", [("regular", r("Daarna,"), "Then,"),
        ("ins", tc("ins", " voor een deel") + tc("ins", ",") + tc("ins", " "), " in part, "),
        ("regular", r("betaalt de huurder."), "the tenant pays.")]),
    ("3", "kept text whose last run gets no English", [("regular", r("De huurder betaalt het loon aan de buurman.")
        + r(" "), "The tenant pays. "), ("ins", tc("ins", "Daarna rust hij."), "Then they rest.")]),
    ("4", "a run beginning with a space, the English with a full stop", [("regular", r("De termijn eindigt"),
        "The term ends"), ("ins", tc("ins", " in mei"), " in May"), ("regular", r(" af."), ".")]),
    ("4", "kept text ending in a space before a full stop", [("regular", r("De termijn eindigt "), "The term ends"),
        ("ins", tc("ins", "."), ".")]),
    ("4", "a struck full stop before a kept word", [("regular", r("Het loon is "), "The wage is"),
        ("del", tc("del", "."), "."), ("regular", r("betaald."), "paid.")]),
    ("5", "a space-only insertion holding a comment's marks", [("regular", '<w:commentRangeStart w:id="1"/>'
        + r("Brief 6"), "Letter 6"), ("ins", wrap("ins", [(" ", "")], MARKS), " "),
        ("regular", r("(d) is weg."), "(d) is gone.")]),
    ("6", "a folded pair with its own look", [("regular", r("Het "), "The "), ("del", wrap("del", [("dack ", HL)]), "roof "),
        ("ins", wrap("ins", [("dak ", HL)]), "roof "), ("regular", r("blijft."), "stays.")]),
    ("6", "a pair holding a bookmark", [("regular", r("Het "), "The "), ("del", wrap("del", [("dack", "")],
        '<w:bookmarkStart w:id="8" w:name="kept"/><w:bookmarkEnd w:id="8"/>'), "roof"),
        ("ins", wrap("ins", [("dak", "")]), "roof"), ("regular", r(" blijft."), " stays.")]),
    ("7", "a space inside a zero-width space, before a deletion", [("regular", r("De huurder betaalt "),
        "The tenant pays " + ZW), ("del", tc("del", "jaarlijks"), ZW + "yearly"), ("ins", tc("ins", " maandelijks"),
        ZW + " monthly"), ("regular", r(" de huur."), " the rent.")]),
    ("7", "...and before an insertion", [("regular", r("De huurder betaalt "), "The tenant pays " + ZW),
        ("ins", tc("ins", "maandelijks "), "monthly " + ZW), ("del", tc("del", "jaarlijks "), ZW + "yearly "),
        ("regular", r("de huur."), ZW + "the rent.")]),
    ("7", "...the neighbour's space behind one", [("regular", r("De sleutel ligt "), "The key lies"),
        ("ins", tc("ins", "daar."), ZW + " there.")]),
    ("7", "a zero-width space with no space beside it", [("regular", r("De tuin is "), "The garden is" + ZW),
        ("ins", tc("ins", "groot."), ZW + "large.")]),
]
# A source edge space the English dropped is put back once where a word follows (rev42): the declared text plus it.
WANT = {("a struck full stop before a kept word", "acc"): "The wage is paid.",
        ("a struck full stop before a kept word", "rej"): "The wage is .paid.",
        ("a zero-width space with no space beside it", "acc"): "The garden is large.",
        ("a zero-width space with no space beside it", "rej"): "The garden is ",
        ("...the neighbour's space behind one", "rej"): "The key lies"}
print("=" * 96)
print(f"SUB-STEP 3.10 - no space undeclared, no anchor dropped (registers A26, A27, A30)  [{args.variant}]"
      + (f"  scripts: {args.scripts}" if args.scripts else ""))
print("=" * 96)
src = TMP / "src.docx"
RELS = MF.STYLE_LINK_RELS.replace("</Relationships>", '<Relationship Id="rId90" Type="http://schemas.openxmlformats.org/'
                                  'officeDocument/2006/relationships/comments" Target="comments.xml"/></Relationships>')
MF.docx(src, "".join("<w:p>" + "".join(x for _, x, _ in segs) + "</w:p>" for _, _, segs in PARAS),
        extra_parts={"word/_rels/document.xml.rels": RELS, "word/comments.xml": COMMENTS},
        extra_ct='<Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.'
                 'wordprocessingml.comments+xml"/>')
notes_path = TMP / "paragraphs.json"
rc, said = run(ROOT / args.variant / "scripts" / "extract_paragraphs.py", src, notes_path)
ok("extraction wrote the notes", notes_path.is_file(), said[-900:])
notes = json.loads(notes_path.read_text(encoding="utf-8"))
for e, (_, label, segs) in zip(notes, PARAS):
    assert [s["type"] for s in e["tc_segments"]] == [t for t, _, _ in segs], (label, e["tc_segments"])
    e["en_segments"] = [{"type": t, "en": en} for t, _, en in segs]
    e["en"] = "".join(en for t, _, en in segs if t != "del")
    e["en_deleted"] = "".join(en for t, _, en in segs if t == "del")
notes_path.write_bytes(json.dumps(notes, ensure_ascii=False, indent=1).encode("utf-8"))
file_receipt(notes_path, ROOT / args.variant)
(TMP / "final" / "word").mkdir(parents=True)
out = TMP / "final" / "word" / "document.xml"
rc, said = run(SCRIPTS / "apply_translations_textmatch.py", src, notes_path, out)
ok("apply delivered the document", rc == 0 and out.is_file(), said[-900:])
if not out.is_file():
    sys.exit("VOID - apply refused the notes:\n" + said[:6000])
rc, said = run(SCRIPTS / "post_process.py", out, "--fix", "--variant", args.variant)
ok("post_process --fix exits 0", rc == 0, said[-900:])
root = etree.parse(str(out)).getroot()
P = list(root.iter(q("p")))
for k, (arm, label, segs) in enumerate(PARAS):
    acc, rej = readings(P[k])
    ok(f"{arm}  {label}: accepting gives the declared text",
       acc == WANT.get((label, "acc"), "".join(en for t, _, en in segs if t != "del").replace(ZW, "")), repr(acc))
    ok(f"{arm}  {label}: rejecting gives the declared text",
       rej == WANT.get((label, "rej"), "".join(en for t, _, en in segs if t != "ins").replace(ZW, "")), repr(rej))
ok("1  each lone space is still an insertion", all(sum(1 for _ in P[k].iter(q("ins"))) == 1 for k in (0, 1)))
marks = {t: sum(1 for _ in P[7].iter(q(t))) for t in ("commentRangeStart", "commentRangeEnd", "commentReference",
                                                      "bookmarkStart", "bookmarkEnd")}
ok("5  the comment's three marks and the bookmark's two are delivered", set(marks.values()) == {1}, str(marks))
run6 = next((x for x in P[8].iter(q("r")) if "roof" in "".join(t.text or "" for t in x.iter(q("t")))), None)
rp = run6.find(q("rPr")) if run6 is not None else None
ok("6  the pair is one plain run with the inserted run's highlight and size",
   not list(P[8].iter(q("ins"), q("del"))) and rp is not None and rp.find(q("highlight")) is not None
   and rp.find(q("sz")) is not None)
ok("6  a pair holding a bookmark keeps it", sum(1 for _ in P[9].iter(q("bookmarkStart"))) == 1)

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for x in FAIL:
    print(f"    XX  {x}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
