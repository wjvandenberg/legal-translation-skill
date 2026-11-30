"""test_ruby_named.py - sub-step 18.6: a RUBY ANNOTATION (register A21), named and not rebuilt.

ON INVENTED DOCUMENTS ONLY. A ruby annotation is a reading set over its base: `w:r > w:ruby > w:rt / w:rubyBase`.
Extraction folds the reading and the base into `text`, glued; apply puts the English back as runs with no notion of
which characters were the reading, so the annotation is destroyed and every character kept. The repair is declared
(PLAN-2-step-b.md section 3.18); this step makes the loss SEEN. What each arm asserts:

  1  extraction prints each paragraph holding a ruby by idx, with its count - a table cell's and a text box's at
     their own paragraph - and the fixed sentence; paragraphs.json carries no new key; a ruby-free twin prints none
  2  the delivered check (`validate_apply.py --delivered --original`) finds `layout`/`ruby`, BLOCKING, where the
     delivery lost the annotation: idx and counts given, --strict exits 1, advisory exits 0; silent where the
     delivery keeps it or the source has none; one of two lost is found too
  3  a loss the pairing does not reach - an undeclared paragraph, an ambiguous text - is one finding more at
     document level, and a paired loss is never counted twice
  4  the body's totals printed and reported; with no original the arm does not run and says so
  5  THE REAL APPLY: its output on an invented ruby paragraph lost the annotation, and the check finds it
  6  repack's repair text names the shape; nothing printed is a word of the document's text

Each check runs with this suite's own interpreter, which the commands below start with lxml.

    uv run --with lxml python tests/test_ruby_named.py
    uv run --with lxml python tests/test_ruby_named.py --variant us
    uv run --with lxml python tests/test_ruby_named.py --scripts <dir>   # e.g. the pin's scripts, for RED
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
sys.path.insert(0, str(ROOT / "tests"))
from read_receipt import file_receipt  # noqa: E402  (apply refuses to start without skill Step 3's receipt)

ap = argparse.ArgumentParser()
ap.add_argument("--variant", choices=("uk", "us"), default="uk")
ap.add_argument("--scripts", default=None, help="a directory holding the scripts under test")
args = ap.parse_args()
SCRIPTS = Path(args.scripts) if args.scripts else ROOT / args.variant / "scripts"
TMP = Path(tempfile.mkdtemp(prefix="s186-ruby-test-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
FAIL, CHECKED = [], 0
READ, BASE, PLAIN = "Zqreading", "Zqbase", "Zqplain words"


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def t(text):
    return f'<w:r><w:t xml:space="preserve">{text}</w:t></w:r>'


def ruby(reading=READ, base=BASE):
    return (f'<w:r><w:ruby><w:rubyPr/><w:rt>{t(reading)}</w:rt>'
            f'<w:rubyBase>{t(base)}</w:rubyBase></w:ruby></w:r>')


def p(*runs):
    return "<w:p>" + "".join(runs) + "</w:p>"


def cell(par):
    return f"<w:tbl><w:tr><w:tc>{par}</w:tc></w:tr></w:tbl>"


def textbox(par):
    return ('<w:p><w:r><w:t xml:space="preserve">Zqouter</w:t></w:r><w:r><w:pict><v:shape '
            'xmlns:v="urn:schemas-microsoft-com:vml"><v:textbox><w:txbxContent>'
            f'{par}</w:txbxContent></v:textbox></v:shape></w:pict></w:r></w:p>')


def doc(body):
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:document xmlns:w="{W}"><w:body>{"".join(body)}<w:sectPr/></w:body></w:document>')


CT = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/>'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.'
      'wordprocessingml.document.main+xml"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
        'officeDocument" Target="word/document.xml"/></Relationships>')
STYLES = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="{W}">'
          '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"/></w:styles>')


def write_docx(path, body):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", CT)
        z.writestr("_rels/.rels", RELS)
        z.writestr("word/document.xml", doc(body))
        z.writestr("word/styles.xml", STYLES)


def run(script, *a):
    return subprocess.run([sys.executable, str(SCRIPTS / script)] + [str(x) for x in a], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env=ENV, cwd=str(ROOT), timeout=600)


def extract(name, body):
    d = TMP / name
    d.mkdir(parents=True, exist_ok=True)
    write_docx(d / "orig.docx", body)
    res = run("extract_paragraphs.py", d / "orig.docx", d / "paragraphs.json")
    notes = json.loads((d / "paragraphs.json").read_text(encoding="utf-8")) \
        if (d / "paragraphs.json").is_file() else None
    return res, notes


def delivered(name, src_body, del_body, en=None, strict=True, original=True, undeclared=()):
    """The notes are extraction's own of the source; each entry's `en` its delivered paragraph's text unless
    `en` maps idx to one. `undeclared` drops those idx from the notes."""
    res, notes = extract(name, src_body)
    d = TMP / name
    out = []
    for e in notes or []:
        if e["idx"] in undeclared or not e["text"].strip():
            continue
        e["en"] = (en or {}).get(e["idx"], e["text"])
        out.append(e)
    (d / "paragraphs.json").write_bytes(json.dumps(out).encode("utf-8"))
    write_docx(d / "delivered.docx", del_body)
    cmd = [d / "paragraphs.json", "--delivered", d / "delivered.docx", "--report-json", d / "r.json"]
    if original:
        cmd += ["--original", d / "orig.docx"]
    if strict:
        cmd.append("--strict")
    r = run("validate_apply.py", *cmd)
    rep = json.loads((d / "r.json").read_text(encoding="utf-8")) if (d / "r.json").is_file() else None
    return r, rep


def rubies(rep):
    return [f for f in (rep or {}).get("findings") or [] if f.get("shape") == "ruby"]


GLUED = READ + BASE

# =========================================================================================
print("\n1. EXTRACTION NAMES THE PARAGRAPH")
res, notes = extract("x1", [p(t(PLAIN)), p(t("Zqlead "), ruby()), p(ruby(), t(" and "), ruby("Zqr2", "Zqb2")),
                            cell(p(ruby())), textbox(p(t("Zqin "), ruby()))])
out = res.stdout or ""
line = next((ln for ln in out.splitlines() if "RUBY ANNOTATION (register A21)" in ln), "")
ok("extraction ran and wrote its notes", res.returncode == 0 and notes is not None, (res.stderr or "")[-400:])
ok("the ruby block is printed", bool(line), out[-600:])
idx_of = {}
for e in notes or []:
    idx_of.setdefault(e["text"], e["idx"])
want = [n for n in (notes or []) if READ in n["text"] or "Zqr2" in n["text"]]
ok("five annotations in four paragraphs are counted", "5 in 4 paragraph(s)" in line, line)
for e in notes or []:
    if "Zqr2" in e["text"]:
        ok("the paragraph holding two is named with its count", f"idx={e['idx']} (2)" in line, line)
    elif e["text"].startswith(GLUED) and len(e["text"]) == len(GLUED):
        ok("a table cell's ruby is named at the cell's paragraph", f"idx={e['idx']} (1)" in line, line)
    elif e["text"].startswith("Zqin"):
        ok("a text box's ruby is named at the text box's own paragraph", f"idx={e['idx']} (1)" in line, line)
    elif e["text"].startswith("Zqlead"):
        ok("a run-level ruby is named at its paragraph", f"idx={e['idx']} (1)" in line, line)
outer = [e for e in notes or [] if e["text"].startswith("Zqouter")]
ok("the text box's outer paragraph is not named", bool(outer) and f"idx={outer[0]['idx']} " not in line, line)
plain = [e for e in notes or [] if e["text"] == PLAIN]
ok("the plain paragraph is not named", bool(plain) and f"idx={plain[0]['idx']} " not in line, line)
ok("the fixed sentence tells the operator the reading arrives glued and the loss is layout/ruby",
   "arrives GLUED to its base" in out and "layout/ruby, blocking" in out, out[-600:])
ok("the reading and its base reach `text` glued, as before (the notes unchanged)",
   any(e["text"] == "Zqlead " + GLUED for e in notes or []), [e["text"] for e in notes or []])
ok("paragraphs.json carries no ruby key",
   all(not any("ruby" in k for k in e) for e in notes or []), sorted({k for e in notes or [] for k in e}))
ok("nothing printed is the document's text", READ not in out and BASE not in out)
res2, notes2 = extract("x2", [p(t(PLAIN)), p(t("Zqother"))])
ok("a ruby-free twin prints no ruby block", res2.returncode == 0 and "RUBY ANNOTATION" not in (res2.stdout or ""),
   (res2.stdout or "")[-300:])

# =========================================================================================
print("\n2. THE DELIVERED CHECK BLOCKS A LOST ANNOTATION")
SRC = [p(t(PLAIN)), p(t("Zqlead "), ruby())]
FLAT = [p(t(PLAIN)), p(t("Zqlead " + GLUED))]
r, rep = delivered("d1", SRC, FLAT)
rb = rubies(rep)
ok("a lost annotation is one finding, class layout, shape ruby, blocking",
   len(rb) == 1 and rb[0]["class"] == "layout" and rb[0]["blocking"] is True, rb)
ok("it names the paragraph's idx and its counts, 1 -> 0",
   len(rb) == 1 and rb[0]["idx"] == 1 and (rb[0]["declared_len"], rb[0]["delivered_len"]) == (1, 0), rb)
ok("--strict exits 1 on it", r.returncode == 1, f"rc={r.returncode} {(r.stderr or '')[-300:]}")
ok("the finding line is printed", any("FINDING" in ln and "ruby" in ln and "idx=1" in ln
                                      for ln in (r.stdout or "").splitlines()), (r.stdout or "")[-800:])
ok("nothing printed is the document's text", READ not in (r.stdout or "") and BASE not in (r.stdout or ""))
r, rep = delivered("d2", SRC, FLAT, strict=False)
ok("advisory, without --strict, exits 0 and still finds it", r.returncode == 0 and len(rubies(rep)) == 1,
   f"rc={r.returncode}")
r, rep = delivered("d3", SRC, SRC)
ok("a delivery that keeps the annotation is silent, --strict exit 0",
   r.returncode == 0 and not rubies(rep), f"rc={r.returncode} {rubies(rep)}")
r, rep = delivered("d4", [p(t(PLAIN)), p(t("Zqother"))], [p(t(PLAIN)), p(t("Zqother"))])
ok("a source with no ruby is silent, --strict exit 0", r.returncode == 0 and not rubies(rep), f"rc={r.returncode}")
TWO = [p(ruby(), t(" Zqmid "), ruby("Zqr2", "Zqb2"))]
ONE = [p(ruby(), t(" Zqmid Zqr2Zqb2"))]
r, rep = delivered("d5", TWO, ONE)
rb = rubies(rep)
ok("one of two lost is found, 2 -> 1", len(rb) == 1 and (rb[0]["declared_len"], rb[0]["delivered_len"]) == (2, 1),
   rb)
res_tb, notes_tb = extract("d6x", [textbox(p(t("Zqin "), ruby()))])
inner = [e["idx"] for e in notes_tb or [] if e["text"].startswith("Zqin")]
outer_tb = [e["idx"] for e in notes_tb or [] if e["text"].startswith("Zqouter")]
# The outer paragraph's `en` is its own text only, as its delivered reading is, so the text arm pairs it too.
r, rep = delivered("d6", [textbox(p(t("Zqin "), ruby()))], [textbox(p(t("Zqin " + GLUED)))],
                   en={i: "Zqouter" for i in outer_tb})
rb = rubies(rep)
lay6 = (rep or {}).get("layout") or {}
ok("the text box case pairs both paragraphs, outer and inner", lay6.get("paired") == 2, lay6.get("paired"))
ok("a text box's lost ruby is found once, at the text box's own paragraph, never at the outer one",
   len(rb) == 1 and inner and rb[0]["idx"] == inner[0], f"{rb} inner={inner}")

# =========================================================================================
print("\n3. A LOSS THE PAIRING DOES NOT REACH")
r, rep = delivered("u1", [p(t(PLAIN)), p(t("Zqlead "), ruby())], [p(t(PLAIN))], undeclared=(1,))
rb = rubies(rep)
ok("an undeclared paragraph's lost ruby is one document-level finding, blocking",
   len(rb) == 1 and rb[0]["idx"] is None and rb[0]["blocking"] is True
   and (rb[0]["declared_len"], rb[0]["delivered_len"]) == (1, 0), rb)
ok("and --strict exits 1 on it", r.returncode == 1, f"rc={r.returncode}")
r, rep = delivered("u2", [p(t("Zqsame "), ruby()), p(t("Zqsame " + GLUED))],
                   [p(t("Zqsame " + GLUED)), p(t("Zqsame " + GLUED))])
rb = rubies(rep)
lr = ((rep or {}).get("layout") or {}).get("ruby") or {}
ok("one text naming a paragraph with a ruby and one without is ambiguous, never judged per paragraph",
   lr.get("ambiguous") == 2, lr)
ok("and the loss is still found, at document level", len(rb) == 1 and rb[0]["idx"] is None, rb)
r, rep = delivered("u3", [p(t(PLAIN)), p(t("Zqlead "), ruby()), p(t("Zqtail "), ruby("Zqr3", "Zqb3"))],
                   [p(t(PLAIN)), p(t("Zqlead " + GLUED))], undeclared=(2,))
rb = rubies(rep)
ok("a paired loss and an unpaired one are two findings, never three",
   sorted((f["idx"] is None, f["declared_len"], f["delivered_len"]) for f in rb) == [(False, 1, 0), (True, 2, 0)],
   rb)

# =========================================================================================
print("\n4. THE TOTALS, AND NO ORIGINAL")
r, rep = delivered("t1", SRC, FLAT)
lr = ((rep or {}).get("layout") or {}).get("ruby") or {}
ok("the report gives the body's totals and the paired count",
   (lr.get("source"), lr.get("delivered"), lr.get("paired_holding"), lr.get("findings")) == (1, 0, 1, 1), lr)
ok("the layout ruby line is printed with them, whole",
   "  layout, ruby (sub-step 18.6) - annotations in the body: source 1, delivered 0; paired paragraphs holding "
   "one 1, ambiguous 0; ruby findings=1" in (r.stdout or "").splitlines(), (r.stdout or "")[-800:])
r, rep = delivered("t1b", [p(t(PLAIN)), p(t("Zqlead "), ruby()), p(t("Zqtail "), ruby("Zqr3", "Zqb3"))],
                   [p(t(PLAIN)), p(t("Zqlead " + GLUED))], undeclared=(2,))
ok("a paired loss and an unpaired one print two findings against two annotations lost",
   "  layout, ruby (sub-step 18.6) - annotations in the body: source 2, delivered 0; paired paragraphs holding "
   "one 1, ambiguous 0; ruby findings=2" in (r.stdout or "").splitlines(), (r.stdout or "")[-800:])
r, rep = delivered("t2", [p(t(PLAIN))], [p(t(PLAIN))])
ok("a ruby-free document prints totals of 0 and 0",
   "annotations in the body: source 0, delivered 0" in (r.stdout or ""), (r.stdout or "")[-500:])
r, rep = delivered("t3", SRC, FLAT, original=False)
ok("with no original the arm does not run, no ruby finding, and the exit is the text arm's",
   not rubies(rep) and "NOT RUN" in (r.stdout or "") and r.returncode == 0, f"rc={r.returncode}")

# =========================================================================================
print("\n5. THE REAL APPLY")
d = TMP / "a1"
res, notes = extract("a1", [p(t(PLAIN)), p(t("Zqlead "), ruby())])
for e in notes or []:
    e["en"] = "Plain English words" if e["text"] == PLAIN else "The lead English " + GLUED
(d / "paragraphs.json").write_bytes(json.dumps(notes).encode("utf-8"))
file_receipt(d / "paragraphs.json", ROOT / args.variant)
ra = subprocess.run([sys.executable, str(SCRIPTS / "apply_translations_textmatch.py"), str(d / "orig.docx"),
                     str(d / "paragraphs.json"), str(d / "out.xml")], capture_output=True, text=True,
                    encoding="utf-8", errors="replace", env=ENV, cwd=str(ROOT), timeout=600)
xml = (d / "out.xml").read_bytes() if (d / "out.xml").is_file() else b""
ok("apply wrote its output", bool(xml), f"rc={ra.returncode} {(ra.stdout or '')[-300:]} {(ra.stderr or '')[-300:]}")
ok("apply destroyed the annotation, every character kept (the declared loss, A21)",
   b"w:ruby" not in xml and b"The lead English " in xml and READ.encode() in xml)
rv = run("validate_apply.py", d / "paragraphs.json", "--delivered", d / "out.xml", "--original", d / "orig.docx",
         "--strict", "--report-json", d / "r.json")
rep = json.loads((d / "r.json").read_text(encoding="utf-8")) if (d / "r.json").is_file() else None
rb = rubies(rep)
ok("the delivered check finds apply's loss at the paragraph, blocking, --strict exit 1",
   len(rb) == 1 and rb[0]["idx"] == 1 and rb[0]["blocking"] is True and rv.returncode == 1,
   f"rc={rv.returncode} {rb} {(rv.stdout or '')[-500:]}")

# =========================================================================================
print("\n6. REPACK'S REPAIR TEXT")
src = (SCRIPTS / "repack_docx.py").read_text(encoding="utf-8")
ok("repack's layout repair names ruby, and that rule 5b is its route",
   "ruby - a ruby annotation, a reading set over its base, that apply" in src
   and "cannot rebuild: the reading now sits beside its base, so it is SKILL.md rule 5b's case" in src)

shutil.rmtree(TMP, ignore_errors=True)
print(f"\n{CHECKED} check(s), {len(FAIL)} failure(s)")
for f in FAIL:
    print(f"  FAILED: {f}")
sys.exit(1 if FAIL else 0)
