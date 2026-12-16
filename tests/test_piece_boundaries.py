"""test_piece_boundaries.py - phase 3, sub-step 3.29, registers A14 and A10: on a paragraph with tracked changes the
English is spread over the source's pieces, and where two pieces look different the seam falls where the source's does -
on the date, number, name or mark both texts share - not wherever the lengths put it.

ON AN INVENTED DOCUMENT ONLY, through the tree's own extraction and apply, the look read back per character:

  1  a highlighted date, its year included, the words after it not - day first, and month first as US English writes it
  2  a highlight that ends on a year, no day before it
  3  a clause number, a separator and an underlined title: the line under the whole title and nothing else
  4  a highlighted name both texts spell alike
  5  the same for struck-through text
  8  what is left of a date or a number whose English stands in the change beside it - figures, marks, half a word -
     takes no word of the English after it
  9  phase 3, step 4 (A14 again, run 17): a date in figures whose English names the month - whole, or its day in the
     change before it - with its year named twice, underlined, beside a tab, or its day still a blank; a blank to
     fill in of another length
  6  nothing shared: the seams stay where the lengths put them
  7  in every paragraph both readings are the declared ones, character for character

RED FIRST: against main's scripts (--scripts <folder>) arms 1 to 5 and 8 fail; against those of 2026-12-16, arm 9.

    uv run --with lxml python tests/test_piece_boundaries.py
    uv run --with lxml python tests/test_piece_boundaries.py --variant us
    uv run --with lxml python tests/test_piece_boundaries.py --scripts <folder>   # e.g. main's uk/scripts, for RED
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

TMP = Path(tempfile.mkdtemp(prefix="s329-pieces-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
ZW = chr(0x200B)
FAIL, CHECKED, N = [], 0, [0]
HL, UL, BD = '<w:highlight w:val="yellow"/>', '<w:u w:val="single"/>', "<w:b/>"


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def q(tag):
    return f"{{{W}}}{tag}"


def runs(tag, pieces):
    return "".join("<w:r><w:tab/></w:r>" if s == "\t" else
                   f'<w:r>{f"<w:rPr>{look}</w:rPr>" if look else ""}<w:{tag} xml:space="preserve">{s}</w:{tag}></w:r>'
                   for s, look in pieces)


def seg(kind, en, *pieces):
    """(type, its XML, its English): pieces are (source text, look)."""
    if kind == "regular":
        return kind, runs("t", pieces), en
    N[0] += 1
    return kind, (f'<w:{kind} w:id="{N[0]}" w:author="A" w:date="2020-01-01T00:00:00Z">'
                  + runs("t" if kind == "ins" else "delText", pieces) + f"</w:{kind}>"), en


END = seg("ins", " Agreed.", (" Akkoord.", ""))
TAIL = " en loopt door tot de oplevering van het gebouw aan de huurder."
TAIL_EN = " and runs until the building has been handed over to the tenant."
# (label, look asked for, text that must carry it and nothing else, segments)
PARAS = [
    ("1  a highlighted date, day first: the whole date and no more", "highlight", "3 May 2031", [seg("regular",
        "The lease of this building begins on 3 May 2031" + TAIL_EN, ("De huur begint op ", ""), ("3 mei 2031", HL),
        (TAIL, "")), END]),
    ("1  ...and month first, as US English writes it", "highlight", "May 3, 2031", [seg("regular",
        "The lease of this building begins on May 3, 2031" + TAIL_EN, ("De huur begint op ", ""), ("3 mei 2031", HL),
        (TAIL, "")), END]),
    ("1  ...in pieces: the source's date cut into three runs", "highlight", "4 June 2032", [seg("regular",
        "It ends, unless renewed by the tenant, on 4 June 2032 at noon.", ("Het eindigt op ", ""), ("4 ", HL),
        ("juni ", HL), ("2032", HL), (" om twaalf uur, tenzij de huurder het verlengt.", "")), END]),
    ("2  a highlight ending on a year", "highlight", "May 2033", [seg("regular",
        "Completion is expected in May 2033, unless the weather holds up the work on the roof.",
        ("De oplevering wordt verwacht in ", ""), ("mei 2033", HL), (", tenzij het weer tegenzit.", "")), END]),
    ("3  a clause number, a separator, an underlined title", "u", "Personal data of both parties", [seg("regular",
        "Clause 5.- Personal data of both parties", ("Artikel 5", BD), (".- ", ""), ("Persoonsgegevens", UL)), END]),
    ("4  a name spelled alike", "highlight", "Voorbeeld Handel", [seg("regular",
        "The keys must be handed to Voorbeeld Handel before the work begins.", ("De sleutels gaan naar ", ""),
        ("Voorbeeld Handel", HL), (" voordat het werk begint en niet later dan die dag.", "")), END]),
    ("5  the same for struck-through text", "highlight", "6 July 2034", [seg("regular", "The roof stays dry.",
        ("Het dak blijft droog.", "")), seg("del", " It was painted on 6 July 2034 by the landlord and the painter.",
        (" Het is geverfd op ", ""), ("6 juli 2034", HL), (" door de verhuurder.", "")), END]),
    ("8  a year and its bracket left beside an inserted date", "highlight", "3 May 2031].", [
        seg("ins", "3 May 2031", ("3 mei ", HL)), seg("regular",
        "]. The tenant pays the rent in full on the first day of each month.", ("2031", HL), ("]", HL), (".", HL),
        (" De huurder betaalt de huur iedere maand op de eerste dag.", "")), END]),
    ("8  ...the figures of a date, the English opening on a comma", "highlight", "4 May 2031,", [
        seg("ins", "4 May 2031", ("4", HL)), seg("regular",
        ", the day on which the tenant moves into the building.", (".5.2031", HL),
        (" is de dag waarop de huurder het gebouw betrekt.", "")), END]),
    ("8  ...half a number word, then a separator and an underlined title", "u", "Personal data of both parties", [
        seg("ins", "Clause 13.", ("der", "")), seg("regular", " Personal data of both parties", ("tiende", BD),
        (".- ", ""), ("Gegevens van beide partijen", UL)), END]),
    ("9  the rest of a date in figures, the struck day and the new one before it", "highlight", "34 May 2031", [
        seg("regular", "The tenant moves in on ", ("De huurder komt op ", "")), seg("del", "3", ("3", HL)),
        seg("ins", "4", ("4", HL)), seg("regular", " May 2031, the day on which the building is handed over.",
        (".5.2031", HL), (" in het gebouw, de dag van de oplevering.", "")), END]),
    ("9  ...its year named a second time in the English", "highlight", "4 May 2031", [
        seg("ins", "4", ("4", HL)), seg("regular", " May 2031, and no later than the last day of 2031 in any case.",
        (".5.2031", HL), (", en in ieder geval niet later dan de laatste dag van dat jaar.", "")), END]),
    ("9  a date in figures, whole", "highlight", "3 May 2031", [seg("regular",
        "The lease of this building begins on 3 May 2031" + TAIL_EN, ("De huur begint op ", ""), ("3.5.2031", HL),
        (TAIL, "")), END]),
    ("9  ...as US English writes it", "highlight", "May 3, 2031", [seg("regular",
        "The lease of this building begins on May 3, 2031" + TAIL_EN, ("De huur begint op ", ""), ("03/05/2031", HL),
        (TAIL, "")), END]),
    ("9  ...underlined", "u", "3 May 2031", [seg("regular",
        "The lease of this building begins on 3 May 2031" + TAIL_EN, ("De huur begint op ", ""), ("3-5-2031", UL),
        (TAIL, "")), END]),
    ("9  ...beside a tab", "highlight", "3 May 2031", [seg("regular",
        "Date of signature\t3 May 2031 in the presence of both parties and of their advisers", ("Datum", ""), ("\t", ""),
        ("3.5.2031", HL), (" te Delft", "")), END]),
    ("9  ...its day still a blank in brackets", "highlight", "[●] May 2031", [seg("regular",
        "The lease of this building begins on [●] May 2031" + TAIL_EN, ("De huur begint op ", ""),
        ("[●].5.2031", HL), (TAIL, "")), END]),
    ("9  a blank to fill in, of another length", "highlight", "__________", [seg("regular",
        "The rent amounts to __________ for each month in which the tenant uses the building.",
        ("De huur is ", ""), ("____", HL), (" voor iedere maand van gebruik door de huurder.", "")), END]),
    ("6  nothing shared", "highlight", None, [seg("regular", "The tenant waters the garden when the sun is low.",
        ("De huurder ", ""), ("besproeit de tuin", HL), (" zodra de zon laag staat.", "")), END]),
]


def run(script, *argv):
    p = subprocess.run([sys.executable, str(script), *map(str, argv)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=ENV, timeout=900)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def deliver(scripts, name):
    """The delivered paragraphs after the tree's extraction and `scripts`' apply."""
    d = TMP / name
    d.mkdir()
    rc, said = run(ROOT / args.variant / "scripts" / "extract_paragraphs.py", SRC, d / "paragraphs.json")
    assert rc == 0, said
    notes = json.loads((d / "paragraphs.json").read_text(encoding="utf-8"))
    for n, (_l, _k, _t, segs) in zip(notes, PARAS, strict=True):
        n["en_segments"] = [{"type": k, "en": en} for k, _x, en in segs]
        n["en"] = "".join(en for k, _x, en in segs if k != "del")
        n["en_deleted"] = "".join(en for k, _x, en in segs if k == "del") or None
    (d / "paragraphs.json").write_bytes(json.dumps(notes, ensure_ascii=False).encode("utf-8"))
    file_receipt(d / "paragraphs.json", scripts.parent)
    rc, said = run(scripts / "apply_translations_textmatch.py", SRC, d / "paragraphs.json", d / "out.xml")
    if not (d / "out.xml").is_file():
        sys.exit(f"apply wrote nothing (exit {rc}):\n{said[-2500:]}")
    return list(etree.parse(str(d / "out.xml")).getroot().iter(q("p")))


def texts(par):
    """[(text, kind, its run's look elements)] for every text of the paragraph."""
    out = []
    for el in par.iter(q("t"), q("delText")):
        rpr = el.getparent().find(q("rPr"))
        kind = next((a.tag.split("}")[1] for a in el.iterancestors() if a.tag in (q("ins"), q("del"))), "regular")
        out.append(((el.text or "").replace(ZW, ""), kind, {c.tag.split("}")[1] for c in rpr} if rpr is not None else set()))
    return out


print("=" * 96)
print(f"SUB-STEP 3.29 - where a look changes inside a tracked-change paragraph (registers A14, A10)  [{args.variant}]"
      + (f"  scripts: {args.scripts}" if args.scripts else ""))
print("=" * 96)
SRC = TMP / "src.docx"
MF.docx(SRC, "".join(MF.p("".join(x for _k, x, _e in segs)) for _l, _k, _t, segs in PARAS),
        extra_parts={"word/_rels/document.xml.rels": MF.STYLE_LINK_RELS})
got = deliver(SCRIPTS, "now")
for par, (label, look, want, segs) in zip(got, PARAS):
    ts = texts(par)
    carried = "".join(t for t, _k, looks in ts if look in looks)
    if want is not None:
        ok(label, carried.strip() == want, f"{look} on {carried!r}")
    else:
        # The rule before this sub-step, from lengths alone: 11, 17 and 25 characters on 49 of English.
        ok("6  nothing shared: the seams stay where the lengths put them", carried == "waters the garden ",
           f"{look} on {carried!r}")
    acc = "".join(t for t, k, _s in ts if k != "del")
    rej = "".join(t for t, k, _s in ts if k != "ins")
    segs = [(k, x, e.replace("\t", "")) for k, x, e in segs]
    ok("7  ...both readings as declared", acc == "".join(e for k, _x, e in segs if k != "del")
       and rej == "".join(e for k, _x, e in segs if k != "ins"), f"{acc!r} / {rej!r}")

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for x in FAIL:
    print(f"    XX  {x}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
