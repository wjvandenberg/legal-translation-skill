"""test_repack_edges.py - phase 3, sub-steps 3.12 and 3.16, registers J3 and F57: what repack leaves at a run's edge, and
what it leaves of the source's track-changes setting.

ON INVENTED DOCUMENTS ONLY, built in a temporary directory and put through the tree's own repack_docx.py:

  1  a space beside a zero-width space, at either edge, in kept, inserted and struck text: the zero-width space goes and
     the element says xml:space="preserve", so Word keeps the space; no text element the pipeline touched is left bare
  2  the source's own bare edge space is left as it came, and an element already marked is not marked twice
  3  the source's w:trackRevisions, in either form, is in the delivery; a source without it gains none

RED FIRST: against main's scripts (--scripts <folder>) arms 1 and 3's keeping fail.

    uv run --with lxml python tests/test_repack_edges.py
    uv run --with lxml python tests/test_repack_edges.py --variant us
    uv run --with lxml python tests/test_repack_edges.py --scripts <folder>   # e.g. main's uk/scripts, for RED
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
ap.add_argument("--scripts", default=None)
args = ap.parse_args()
SCRIPTS = Path(args.scripts).resolve() if args.scripts else ROOT / args.variant / "scripts"
sys.path.insert(0, str(ROOT / "tests"))
import make_fixtures as MF  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="s312-edges-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
ZW = chr(0x200B)
FAIL, CHECKED = [], 0
TC = 'w:author="A" w:date="2020-01-01T00:00:00Z"'
SET_CT = ('<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.'
          'wordprocessingml.settings+xml"/>')


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def t(text, tag="t", mark=""):
    return f"<w:r><w:{tag}{mark}>{text}</w:{tag}></w:r>"


def repack(name, body_in, body_out, notes, setting=None):
    """The members of the delivery, or None, and what repack printed."""
    d = TMP / name
    (d / "final" / "word").mkdir(parents=True)
    parts = {}
    if setting is not None:
        parts["word/settings.xml"] = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:settings {MF.W}>'
                                      f'<w:zoom w:percent="100"/>{setting}</w:settings>')
    MF.docx(d / "orig.docx", body_in, extra_parts=parts, extra_ct=SET_CT if parts else "")
    MF.docx(d / "shape.docx", body_out)
    with zipfile.ZipFile(d / "shape.docx") as z:
        (d / "final" / "word" / "document.xml").write_bytes(z.read("word/document.xml"))
    (d / "paragraphs.json").write_bytes(json.dumps(notes, ensure_ascii=False).encode("utf-8"))
    (d / "source_language.json").write_bytes(b'{"source_language": "dutch"}')
    p = subprocess.run(["uv", "run", "--with", "lxml", "python", str(SCRIPTS / "repack_docx.py"), str(d / "orig.docx"),
                        str(d / "final" / "word" / "document.xml"), str(d / "out.docx"), "--paragraphs",
                        str(d / "paragraphs.json")], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=ENV, timeout=600)
    said = (p.stdout or "") + (p.stderr or "")
    if not (d / "out.docx").is_file():
        return None, said
    with zipfile.ZipFile(d / "out.docx") as z:
        return {n: z.read(n).decode("utf-8") for n in z.namelist() if n.endswith(".xml")}, said


print("=" * 96)
print(f"SUB-STEPS 3.12 AND 3.16 - a run's edge space and the track-changes setting (registers J3, F57)  [{args.variant}]"
      + (f"  scripts: {args.scripts}" if args.scripts else ""))
print("=" * 96)
KEEP = ' xml:space="preserve"'
src = ("<w:p>" + t("Het loon is ", mark=KEEP) + f'<w:ins w:id="1" {TC}>' + t("negen") + "</w:ins>"
       + f'<w:del w:id="2" {TC}>' + t("acht ", "delText", KEEP) + "</w:del>" + t(" euro.", mark=KEEP) + "</w:p>"
       + "<w:p>" + t("Het dak ") + t("blijft.") + "</w:p>")
out = ("<w:p>" + t("The wage is " + ZW) + f'<w:ins w:id="1" {TC}>' + t("nine") + "</w:ins>"
       + f'<w:del w:id="2" {TC}>' + t(ZW + " eight", "delText") + "</w:del>" + t(ZW + " euros." + ZW, mark=KEEP) + "</w:p>"
       + "<w:p>" + t("The roof ") + t("stays.") + "</w:p>")
notes = [{"idx": 0, "text": "Het loon is negen euro.", "deleted_text": "acht ", "en": "The wage is nine euros.",
          "en_deleted": " eight", "runs": [], "has_track_changes": True,
          "en_segments": [{"type": "regular", "en": "The wage is " + ZW}, {"type": "ins", "en": "nine"},
                          {"type": "del", "en": ZW + " eight"}, {"type": "regular", "en": ZW + " euros." + ZW}]},
         {"idx": 1, "text": "Het dak blijft.", "en": "The roof stays.", "runs": []}]
got, said = repack("edges", src, out, notes)
doc = (got or {}).get("word/document.xml", "")
ok("repack delivered the document", bool(doc), said[-900:])
els = re.findall(r"<w:(?:t|delText)((?:\s[^>]*)?)>([^<]*)</w:", doc)
ok("1  no zero-width space is left", bool(doc) and ZW not in doc)
for text in ("The wage is ", " eight", " euros."):
    ok(f"1  {text!r} is marked preserve", [a.count("preserve") for a, s in els if s == text] == [1], str(els))
ok("2  the source's own bare edge space is as it came", [a for a, s in els if s == "The roof "] == [""], str(els))
print()
PLAIN = "<w:p>" + t("Het dak blijft.") + "</w:p>", "<w:p>" + t("The roof stays.") + "</w:p>"
for k, (label, setting, want) in enumerate((("on, the short form", "<w:trackRevisions/>", 1),
                                            ("on, with a value", '<w:trackRevisions w:val="true"/>', 1),
                                            ("absent", "", 0))):
    got, said = repack(f"set{k}", *PLAIN, [dict(notes[1], idx=0)], setting)
    s = (got or {}).get("word/settings.xml", "")
    ok(f"3  the source's setting {label}: the delivery's is the same", bool(s) and s.count("<w:trackRevisions") == want
       and setting in s, said[-500:] if not s else s[-200:])

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for x in FAIL:
    print(f"    XX  {x}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
