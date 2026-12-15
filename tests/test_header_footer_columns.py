# -*- coding: utf-8 -*-
"""A HEADER OR FOOTER LAID OUT IN TABBED COLUMNS KEEPS ITS COLUMNS (phase 3, sub-step 3.21; register A31).

translate_headers_footers.py joined a footer's left, centre and right texts into one glued string, and wrote the whole
English into the first of them with the tabs behind it. Every part below is invented. The script runs as the operator
runs it, --extract then --apply, and the result is read by this file's own reader, never by the script's.

    uv run --with lxml python tests/test_header_footer_columns.py
    uv run --with lxml python tests/test_header_footer_columns.py --variant us
"""
import argparse
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from lxml import etree

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--variant", default="uk", choices=("uk", "us"))
SCRIPTS = ROOT / ap.parse_args().variant / "scripts"
TMP = tempfile.TemporaryDirectory(prefix="hf-columns-")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
F1 = "word/footer1.xml"
sys.path.insert(0, str(SCRIPTS))
import validate_apply as VA  # noqa: E402

checked, failed = 0, []


def ok(label, cond, detail=""):
    global checked
    checked += 1
    print(("  OK   " if cond else "  XX   ") + label + (f"   {detail}" if not cond else ""))
    if not cond:
        failed.append(label)


def t(s):
    return f'<w:t xml:space="preserve">{s}</w:t>'


def r(*inner, look=""):
    return f'<w:r>{"<w:rPr>" + look + "</w:rPr>" if look else ""}{"".join(inner)}</w:r>'


TAB, BR, BOLD = "<w:tab/>", "<w:br/>", "<w:b/>"


def field(name, cached):
    return (r('<w:fldChar w:fldCharType="begin"/>') + r(f"<w:instrText> {name} </w:instrText>")
            + r('<w:fldChar w:fldCharType="separate"/>') + r(t(cached)) + r('<w:fldChar w:fldCharType="end"/>'))


STOPS = '<w:pPr><w:tabs><w:tab w:val="center" w:pos="4536"/><w:tab w:val="right" w:pos="9072"/></w:tabs></w:pPr>'


def shown(xml):
    """Each paragraph as Word lays it out: text, a tab, a line break; a deleted tab is not shown."""
    out = []
    for p in etree.fromstring(xml).iter(f"{{{W}}}p"):
        s = ""
        for el in p.iter():
            if any(a.tag == f"{{{W}}}del" for a in el.iterancestors()) or el.getparent().tag != f"{{{W}}}r":
                continue
            s += {"t": el.text or "", "tab": "\t", "ptab": "\t", "br": "\n"}.get(etree.QName(el).localname, "")
        out.append(s)
    return out


def case(name, para, en, edit=None):
    """--extract, fill each entry with `en` (a list), --apply."""
    d = Path(TMP.name) / name
    d.mkdir()
    ftr = f'<w:ftr xmlns:w="{W}">' + "".join(f"<w:p>{STOPS}{x}</w:p>" for x in para) + "</w:ftr>"
    body = f'<w:document xmlns:w="{W}"><w:body><w:p>{r(t("Alpha"))}</w:p></w:body></w:document>'
    with zipfile.ZipFile(d / "orig.docx", "w") as z:
        z.writestr("word/document.xml", body)
        z.writestr(F1, ftr)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")

    def go(*a):
        return subprocess.run([sys.executable, str(SCRIPTS / "translate_headers_footers.py"), str(d / "orig.docx"), *a],
                              capture_output=True, text=True, encoding="utf-8", env=env, timeout=120)
    go("--extract", str(d / "headers_footers.json"))
    sc = json.loads((d / "headers_footers.json").read_text(encoding="utf-8"))
    seen = [e["text"] for e in sc]
    for e, x in zip(sc, en):
        e["en"] = x
        if edit:
            edit(e)
    (d / "headers_footers.json").write_bytes(json.dumps(sc, ensure_ascii=False).encode("utf-8"))
    run = go(str(d / "out"), "--apply", str(d / "headers_footers.json"))
    made = d / "out" / F1
    return seen, sc, run.returncode, run.stdout + run.stderr, made.read_bytes() if made.is_file() else None, d


def delivered(d, xml):
    """The delivered check's findings on this footer."""
    with zipfile.ZipFile(d / "orig.docx") as zi, zipfile.ZipFile(d / "deliv.docx", "w") as zo:
        for n in zi.namelist():
            zo.writestr(n, xml if n == F1 else zi.read(n))
    _s, findings, _l = VA.check_sides(str(d / "deliv.docx"), str(d / "orig.docx"), str(d))
    return [(f["class"], f["shape"]) for f in findings]


def strict(d):
    (d / "paragraphs.json").write_text(json.dumps([{"idx": 0, "text": "Alpha"}]), encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()):
        return VA.check_extraction_completeness(str(d / "orig.docx"), str(d / "paragraphs.json"), strict=True)


def good(name, para, want_text, en, want=None):
    seen, sc, rc, out, xml, d = case(name, para, en)
    ok(f"{name}: the scaffold shows the operator each tab and break", seen == want_text, str(seen))
    ok(f"{name}: the English stands in its columns", rc == 0 and xml and shown(xml) == (want or en),
       f"rc={rc} {shown(xml) if xml else out[-300:]}")
    ok(f"{name}: the delivered check finds nothing", xml is not None and delivered(d, xml) == [],
       str(xml and delivered(d, xml)))
    ok(f"{name}: the completeness check accepts the capture", strict(d) == 0)
    return sc, xml


three = [r(t("Vertrouwelijk")) + r(TAB) + r(t("Con"), look=BOLD) + r(t("cept"), look=BOLD) + r(TAB) + r(t("Versie twee"))]
sc, xml = good("three columns", three, ["Vertrouwelijk\tConcept\tVersie twee"], ["Confidential\tDraft\tVersion two"])
root = etree.fromstring(xml) if xml else None
ok("the bold centre column is still the bold one",
   root is not None and [x.text or "" for x in root.iter(f"{{{W}}}t")
                         if x.getparent().find(f"{{{W}}}rPr/{{{W}}}b") is not None] == ["Draft", ""])
ok("the runs' offsets count into the text the operator sees",
   all(sc[0]["text"][x["start"]:x["end"]] == x["text"] for x in sc[0]["runs"]), str(sc[0]["runs"]))
good("one run holds it all", [r(t("Links"), TAB, t("Midden"), '<w:ptab w:alignment="right"/>', t("Rechts"))],
     ["Links\tMidden\tRechts"], ["Left\tMiddle\tRight"])
good("page numbers on the right",
     [r(t("Concept")) + r(TAB, TAB, t("Blad ")) + field("PAGE", "3") + r(t(" van ")) + field("NUMPAGES", "8")],
     ["Concept\t\tBlad <<PAGE>> van <<NUMPAGES>>"], ["Draft\t\tPage <<PAGE>> of <<NUMPAGES>>"],
     ["Draft\t\tPage 3 of 8"])
good("a column after a field", [field("PAGE", "3") + r(TAB, t("Ontwerp"))], ["<<PAGE>>\tOntwerp"],
     ["<<PAGE>>\tDesign"], ["3\tDesign"])
good("two lines", [r(t("Voorbeeld Holding"), BR, t("Dijkweg negen"))], ["Voorbeeld Holding\nDijkweg negen"],
     ["Example Holding\n9 Dijkweg"])
good("only the right column is filled, and the operator left the tabs out", [r(TAB, TAB, t("Bijlage"))],
     ["\t\tBijlage"], ["Schedule"], ["\t\tSchedule"])
deleted = '<w:del w:id="1" w:author="A"><w:r><w:tab/></w:r></w:del>'
good("a deleted tab and a page break separate nothing",
     [r(t("Eerste ")) + deleted + r('<w:br w:type="page"/>') + r(t("deel"))], ["Eerste deel"], ["Part one"],
     ["Part one\n"])


def flatten(e):
    e["text"] = e["text"].replace("\t", "")


_s, _sc, rc, out, xml, d = case("a scaffold from before", three, ["Confidential draft version two"], flatten)
ok("a scaffold written before the tabs showed still applies, as it did", rc == 0 and xml
   and shown(xml) == ["Confidential draft version two\t\t"], f"rc={rc}")
ok("and says so", "NOTE: 1 paragraph(s) laid out with tabs" in out)
ok("and the delivered check reads it as that scaffold does", xml is not None and delivered(d, xml) == [])

_s, _sc, rc, out, xml, _d = case("a column too few", three, ["Confidential\tDraft version two"])
ok("an English with a column too few is REFUSED, exit 1, nothing written", rc == 1 and xml is None, f"rc={rc}")
ok("the refusal names the paragraph and both counts, never its text",
   "word/footer1.xml, paragraph 0: the source has 2 tab(s)" in out and "Confidential" not in out, out[-400:])
_s, _sc, rc, out, xml, _d = case("a refusal writes no part", three + [r(t("Los"))], ["Confidential Draft", "Loose"])
ok("one refused paragraph writes nothing at all", rc == 1 and xml is None, f"rc={rc}")

_s, _sc, rc, out, xml, d = case("columns moved", three, ["Confidential\tDraft\tVersion two"])
wrong = (xml or b"").replace(b">Draft<", b">DraftVersion two<", 1).replace(b">Version two<", b"><")
ok("the delivered check still reports a text in the wrong column",
   bool(xml) and ("side-hf", "other") in delivered(d, wrong), str(xml and delivered(d, wrong)))

TMP.cleanup()
print(f"\n{checked} check(s), {len(failed)} failure(s)" + "".join(f"\n  FAIL  {x}" for x in failed))
sys.exit(1 if failed else 0)
