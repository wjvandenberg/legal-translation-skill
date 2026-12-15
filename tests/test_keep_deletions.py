"""test_keep_deletions.py - phase 3, sub-step 3.6, register B3: a tracked DELETION of punctuation or of a space is
kept, so that rejecting all changes always restores the original.

ON AN INVENTED DOCUMENT ONLY, built with tests/make_fixtures.py in a temporary directory and put through the tree's
own extract_paragraphs.py, an operator's English (a mirror, so each reading has one right answer), apply and
post_process --fix. Two readings are then taken from the delivered XML: ACCEPT (w:t outside any w:del) and REJECT
(w:t and w:delText outside any w:ins), and compared with the two readings of the declared English.

  1  a struck full stop, two struck brackets round a date in kept text, a struck dotted line replaced by a name, a
     struck space between two words: both readings exactly the declared ones, and the deletion count as the source's
  2  other debris still goes: a deletion with no text, an orthographic del/ins pair of the same English
  3  a deleted space beside an inserted word is no pair, and stays
  4  the strip pass alone: a deletion holding a zero-width space only is removed; its printed line counts the kept
  5  a second strip run changes nothing

RED FIRST: against main's two scripts (--scripts <folder>) arm 1's readings and count and arms 3 and 4's count fail.

    uv run --with lxml python tests/test_keep_deletions.py
    uv run --with lxml python tests/test_keep_deletions.py --variant us
    uv run --with lxml python tests/test_keep_deletions.py --scripts <folder>   # e.g. main's uk/scripts, for RED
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

TMP = Path(tempfile.mkdtemp(prefix="s306-keep-"))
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


# (label, [(type, source, english), ...], deletions expected)
PARAS = [
    ("a struck full stop", [("regular", "Het loon is betaald", "The wage is paid"), ("del", ".", "."),
                            ("ins", " door de huurder.", " by the tenant.")], 1),
    ("two struck brackets round a kept date", [("regular", "De datum is ", "The date is "), ("del", "[", "["),
                                               ("regular", "1 mei 2031", "1 May 2031"), ("del", "]", "]"),
                                               ("regular", " of later.", " or later.")], 2),
    ("a struck dotted line a name replaces", [("regular", "Naam: ", "Name: "), ("del", "........", "........"),
                                              ("ins", "Voorbeeld Handel", "Example Trading")], 1),
    ("a struck space between two words", [("regular", "De huurder tekent", "The tenant signs"), ("del", " ", " "),
                                          ("ins", ", samen", ", jointly"), ("regular", " met de bank.", " with the bank.")], 1),
    ("a struck space that was the only space", [("regular", "Het dak", "The roof"), ("del", " ", " "),
                                                ("ins", "-", "-"), ("regular", "terras blijft.", "terrace stays.")], 1),
]
print("=" * 96)
print(f"SUB-STEP 3.6 - tracked deletions kept (register B3)  [{args.variant}]"
      + (f"  scripts: {args.scripts}" if args.scripts else ""))
print("=" * 96)
src = TMP / "src.docx"
body = "".join("<w:p>" + "".join(r(s) if t == "regular" else tc(t, s) for t, s, _ in segs) + "</w:p>"
               for _, segs, _ in PARAS)
MF.docx(src, body, extra_parts={"word/_rels/document.xml.rels": MF.STYLE_LINK_RELS})
notes_path = TMP / "paragraphs.json"
rc, said = run(ROOT / args.variant / "scripts" / "extract_paragraphs.py", src, notes_path)
ok("extraction wrote the notes", notes_path.is_file(), said[-900:])
notes = json.loads(notes_path.read_text(encoding="utf-8"))
for e, (_, segs, _) in zip(notes, PARAS):
    assert [s["type"] for s in e["tc_segments"]] == [t for t, _, _ in segs], e["tc_segments"]
    e["en_segments"] = [{"type": t, "en": en} for t, _, en in segs]
    e["en"] = "".join(en for t, _, en in segs if t != "del")
    e["en_deleted"] = "".join(en for t, _, en in segs if t == "del")
notes_path.write_bytes(json.dumps(notes, ensure_ascii=False, indent=1).encode("utf-8"))
file_receipt(notes_path, ROOT / args.variant)
(TMP / "final" / "word").mkdir(parents=True)
out = TMP / "final" / "word" / "document.xml"
rc, said = run(SCRIPTS / "apply_translations_textmatch.py", src, notes_path, out)
ok("apply delivered the document", rc == 0 and out.is_file(), said[-500:])
rc, said = run(SCRIPTS / "post_process.py", out, "--fix", "--variant", args.variant)
ok("post_process --fix exits 0", rc == 0, said[-700:])

print("\n1  both readings are the declared ones")
P = list(etree.parse(str(out)).getroot().iter(q("p")))
for k, (label, segs, dels) in enumerate(PARAS):
    acc, rej = readings(P[k])
    want_acc = "".join(en for t, _, en in segs if t != "del")
    want_rej = "".join(en for t, _, en in segs if t != "ins")
    ok(f"{label}: accepting gives the declared text", acc == want_acc, repr(acc))
    ok(f"{label}: rejecting restores the original", rej == want_rej, repr(rej))
    ok(f"{label}: {dels} deletion(s), as the source", sum(1 for _ in P[k].iter(q("del"))) == dels)

print("\n2 to 5  the strip pass alone")
HEAD = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document xmlns:w="{W}"><w:body>'


def strip(body):
    f = TMP / "strip.xml"
    f.write_bytes((HEAD + f"<w:p>{body}</w:p>" + "</w:body></w:document>").encode("utf-8"))
    rc, said = run(SCRIPTS / "strip_noop_tracked_changes.py", f)
    par = next(etree.parse(str(f)).getroot().iter(q("p")))
    return rc, said, par, f


rc, said, par, _ = strip(r("One") + tc("del", "") + r(" two"))
ok("2  a deletion with no text goes", rc == 0 and not list(par.iter(q("del"))))
rc, said, par, _ = strip(r("The ") + tc("del", "roof") + tc("ins", "roof") + r(" holds"))
ok("2  an orthographic pair collapses to plain text", rc == 0 and not list(par.iter(q("del"), q("ins")))
   and readings(par) == ("The roof holds",) * 2)
rc, said, par, _ = strip(r("The") + tc("del", " ") + tc("ins", "") + r("roof"))
ok("3  a deleted space beside an empty insertion is kept, the empty insertion gone",
   len(list(par.iter(q("del")))) == 1 and not list(par.iter(q("ins"))) and readings(par) == ("Theroof", "The roof"),
   repr(readings(par)))
rc, said, par, f = strip(r("A") + tc("del", ZW) + r("B") + tc("del", ".") + r("C") + tc("del", " ") + r("D"))
m = re.search(r"(\d+) deletion\(s\) of punctuation or a space", said)
ok("4  a zero-width-only deletion goes, the full stop and the space stay",
   readings(par) == ("ABCD", "AB.C D") and len(list(par.iter(q("del")))) == 2, repr(readings(par)))
ok("4  ...and the printed line counts the two kept", bool(m) and m.group(1) == "2", said.strip())
first = f.read_bytes()
run(SCRIPTS / "strip_noop_tracked_changes.py", f)
ok("5  a second run changes nothing", f.read_bytes() == first)

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for x in FAIL:
    print(f"    XX  {x}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
