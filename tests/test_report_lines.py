"""test_report_lines.py - sub-step 3.27 of phase 3: a report line says what happened (register G16, G17, E17).

ON INVENTED INPUT ONLY, built in a temporary directory. Each arm runs the tree's own script, or imports it, and reads
what an operator would read:

  1  apply: a contents-shaped row it declines, its tabs authored in `en`, is not reported as tabs dropped (G16 a)
  2  headers and footers: nothing to extract exits 0, as the numbering and comment scripts do (G16 b)
  3  the completeness report lists captures only, never the pipeline's own records (G16 c)
  4  an attachment label in capitals is a label; a legislation reference still is not (G16 d)
  5  the ratio check calls its preview the source's, whatever the language (G16 e)
  6  repack's cross-check claims no disagreement where a detector gave no answer (G16 f)
  7  a preposition before punctuation fires beside a tracked-change seam and nowhere else (G17); every other rule
     still reads the whole view
  8  the two battery rows of the energy lexicon no longer contradict each other (E17)

  9  sub-step 3.30: the US tree prints "expiry" only where it is marked as the UK form, and both trees' variant table
     holds the pair (E20)
 10  sub-step 3.30: the heading over the operative provisions gives both forms, its own tree's default first (U1)

RED FIRST: with --trees <a folder holding main's uk/ and us/>, arms 1 to 8 each fail. Exit 0 all pass, 1 otherwise.

    uv run --with lxml python tests/test_report_lines.py
    uv run --with lxml python tests/test_report_lines.py --trees <folder>   # main's trees, for RED
"""
import argparse
import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--trees", default=str(ROOT))
TREES = Path(ap.parse_args().trees).resolve()
sys.path.insert(0, str(ROOT / "tests"))
from read_receipt import file_receipt  # noqa: E402

ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
FAIL, CHECKED = [], 0
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
RELS = (HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship '
        'Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/></Relationships>')
STYLES = (HEAD + f'<w:styles xmlns:w="{W}"><w:style w:type="paragraph" w:default="1" w:styleId="Normal"/></w:styles>')


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def run(tree, script, *args):
    r = subprocess.run([sys.executable, str(TREES / tree / "scripts" / script), *map(str, args)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=ENV, timeout=600)
    return r.returncode, r.stdout + r.stderr


def module(tree, name):
    folder = str(TREES / tree / "scripts")
    sys.path.insert(0, folder)
    try:
        spec = importlib.util.spec_from_file_location(f"{name}_{tree}", Path(folder) / f"{name}.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    finally:
        sys.path.remove(folder)
        for k in [k for k, v in sys.modules.items() if str(getattr(v, "__file__", "") or "").startswith(folder)]:
            del sys.modules[k]


def write_docx(path, body):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", HEAD + f'<w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>')
        z.writestr("word/_rels/document.xml.rels", RELS)
        z.writestr("word/styles.xml", STYLES)
    return path


def line(out, start):
    return next((ln.strip() for ln in out.splitlines() if ln.strip().startswith(start)), "")


def seg(*pairs):
    return [{"type": t, "en": s} for t, s in pairs]


for tree in ("uk", "us"):
    print(f"\n[{tree}]")
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        tabbed = "".join(f"<w:r>{x}</w:r>" for x in ("<w:t>Plaats</w:t>", "<w:tab/>", "<w:t>Datum</w:t>", "<w:tab/>",
                                                     "<w:t>Naam</w:t>"))
        src = write_docx(wd / "src.docx", f"<w:p>{tabbed}</w:p><w:p><w:r><w:t>Gewone tekst.</w:t></w:r></w:p>")
        notes = wd / "paragraphs.json"
        run(tree, "extract_paragraphs.py", src, notes)
        data = json.loads(notes.read_text(encoding="utf-8"))
        data[0]["en"], data[1]["en"] = "Place\tDate\tName", "Plain text."
        notes.write_bytes(json.dumps(data, ensure_ascii=False).encode("utf-8"))
        file_receipt(notes, TREES / tree)
        (wd / "source_language.json").write_bytes(b'{"language": "dutch", "declared_by": "operator"}')

        rc, out = run(tree, "apply_translations_textmatch.py", src, notes, wd / "final" / "word" / "document.xml")
        got = line(out, "TOC tab placement")
        ok("1  the declined row whose tabs are authored is not reported as dropped", rc == 0 and "1 declined" in got
           and "1 of the declined keep the tabs authored in `en`; 0 author none" in got, f"rc {rc}: {got}")

        rc, out = run(tree, "translate_headers_footers.py", src, "--extract", wd / "hf_scaffold.json")
        ok("2  a document with no header or footer part exits 0 and says there is nothing to translate",
           rc == 0 and "nothing to translate" in out, f"rc {rc}: {out[-120:]}")

        rc, out = run(tree, "validate_apply.py", notes, "--extraction-completeness", src)
        got = line(out, "capture files read")
        ok("3  the completeness report lists paragraphs.json and none of the pipeline's own records",
           rc == 0 and ": 1 ['paragraphs.json']" in got, f"rc {rc}: {got}")

        m = module(tree, "translate_numbering")
        caps = wd / "caps.json"
        said = {}
        for name, en in (("ANNEX 1", "ANNEX 1 applies."), ("SCHEDULE A", "SCHEDULE A applies."),
                         ("law", "ANNEX III of the Directive applies."), ("plain", "The annex applies.")):
            caps.write_bytes(json.dumps([{"idx": 0, "en": en}]).encode("utf-8"))
            said[name] = m.declared_attachment_label(str(caps))[0]
        ok("4  a label in capitals is read, a legislation reference and a bare word are not",
           said == {"ANNEX 1": "Annex", "SCHEDULE A": "Schedule", "law": None, "plain": None}, str(said))

        short = wd / "short" / "paragraphs.json"
        short.parent.mkdir()
        short.write_bytes(json.dumps([{"idx": 0, "text": "De partijen komen het volgende overeen. " * 8, "en": "The."}])
                          .encode("utf-8"))
        rc, out = run(tree, "validate_translations.py", short)
        ok("5  the preview of a Dutch source is labelled source, never IT", rc == 2 and "source: De partijen" in out
           and "IT:" not in out and "IT=" not in out, f"rc {rc}: {line(out, 'IT')}")

        m = module(tree, "repack_docx")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            m._cross_check_language(("dutch", "supported", "declared"), None)
        ok("6  no answer from a detector is not reported as a disagreement, and the declaration is said to be used",
           "do not agree" not in buf.getvalue() and "The declaration is used." in buf.getvalue(), buf.getvalue()[-160:])

        m = module(tree, "validate_reject_all")
        cases = {
            "far from a seam": (seg(("regular", "The goods it paid for, and "), ("del", "the old "), ("ins", "the new "),
                                    ("regular", "list, apply.")), []),
            "the noun went with a deletion": (seg(("regular", "under the terms of "), ("del", "the Lease"),
                                                  ("regular", ", the rent is due.")), ["stranded_preposition"]),
            "a double article far from a seam": (seg(("regular", "See the a list; "), ("ins", "new "),
                                                     ("regular", "terms apply.")), ["double_article"]),
        }
        for name, (segs, want) in cases.items():
            p = wd / "segs.json"
            p.write_bytes(json.dumps([{"idx": 0, "en_segments": segs}]).encode("utf-8"))
            hits, total = m.validate(str(p), [])
            got = sorted({n for h in hits for n, _s in h["accept_hits"] + h["reject_hits"]})
            ok(f"7  {name}: {want or 'silent'}", total == 1 and got == want, f"got {got}")

    rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in
            (TREES / tree / "references" / "energy-infrastructure.md").read_text(encoding="utf-8").splitlines()
            if ln.startswith("| energy storage system")]
    offered = any("battery" in r[0] for r in rows)
    avoided = any(a.strip().startswith("battery") for r in rows for a in r[2].split(";"))
    ok("8  battery is offered by the one row and avoided by neither", len(rows) == 2 and offered and not avoided,
       f"{len(rows)} rows, offered {offered}, avoided {avoided}")

    files = [p for d in ("references", "sub-lexicons") for p in sorted((TREES / tree / d).glob("*.md"))]
    text = {p.name: p.read_text(encoding="utf-8") for p in files}
    pair = {"uk": "| expiry | expiration |", "us": "| expiration | expiry |"}[tree]
    ok("9  the variant table gives expiration and expiry", pair in text["general-legal.md"])
    if tree == "us":
        bare = sorted(n for n, t in text.items() if re.search(r"expiry(?! \(UK\))", t.replace(pair, ""), re.I))
        ok("9  no US row prints the UK word unmarked", len(files) > 100 and not bare, f"{len(files)} files; {bare}")
    want = {"uk": "CLAUSES (UK default) / SECTIONS (US)", "us": "SECTIONS (US default) / CLAUSES (UK)"}[tree]
    got = [ln for ln in text["spanish-general-legal.md"].splitlines() if ln.startswith("| ESTIPULACIONES |")]
    ok("10 the collective heading gives both forms, own default first", len(got) == 1 and want in got[0], str(got)[:120])
    ok("10 and the general reference rules it for every language", f"| The heading over them all | {want} |"
       in text["general-legal.md"])

print(f"\n  {CHECKED} check(s), {len(FAIL)} failure(s)")
sys.exit(1 if FAIL else 0)
