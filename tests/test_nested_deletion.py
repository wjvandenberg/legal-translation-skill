"""test_nested_deletion.py - register F1, phase 5 step 4: words one author INSERTED and another STRUCK IN PART are
translated, in both directions, so nothing of the source language is left even with all markup shown.

Word writes such an edit as ONE insertion holding the kept words AND the other author's deletion. Until this step
the struck words reached the notes' `deleted_text` and no segment, and apply wrote only the kept words: the struck
ones stayed in the source language. Into Dutch the delivered-document check then refused the file, into English
the remnant block - run 20, an English contract into Dutch, stopped there (Wouter: "Translate it, both ways").

ON TWO INVENTED FIXTURES (`tests/fixtures/nested-deletion-nl.docx`, Dutch into English, and `-en.docx`, English
into Dutch, the same shape - `make_fixtures.NESTED_SHAPE`), through the tree's own declaration, extraction, apply,
post_process --fix, validate_apply --strict and repack, the delivered file read back:

  1  extraction gives every struck piece its own `ins_then_del` segment, in its place between the kept words
  2  every step exits 0, so the file is delivered
  3  the struck words in the delivery are the translation, piece for piece
  4  accepting every change gives the translated kept text; rejecting every change gives the text before it
  5  not one piece of the source language is left anywhere in the document
  6  every tracked change keeps its author, date and number
  7  an insertion holding NOTHING but the other author's deletion (paragraph 5) is still removed whole by the
     tidy-up - and the check after the tidy-up no longer demands the words it removed; a plain deletion and
     insertion with no nesting (paragraph 6) are delivered as before

RED FIRST, measured 2026-12-18 against main 38d70be (--scripts <folder>), both trees: 26 of 54 checks fail - arm 1
(no segment for the struck words), arm 2 (the check after the tidy-up stops post_process on paragraph 5's removed
words, so nothing is delivered), arms 3 and 5 (the struck words stay in the source language). Arms 4, 6 and 7 hold
on main too, read from apply's output there: the kept words were never the fault.

    uv run --with lxml python tests/test_nested_deletion.py
    uv run --with lxml python tests/test_nested_deletion.py --variant us
    uv run --with lxml python tests/test_nested_deletion.py --scripts <folder>   # e.g. main's uk/scripts, for RED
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
ap = argparse.ArgumentParser()
ap.add_argument("--variant", choices=("uk", "us"), default="uk")
ap.add_argument("--scripts", default=None)
args = ap.parse_args()
SCRIPTS = Path(args.scripts).resolve() if args.scripts else ROOT / args.variant / "scripts"
sys.path.insert(0, str(ROOT / "tests"))
from lxml import etree  # noqa: E402
import make_fixtures as MF  # noqa: E402
from read_receipt import file_receipt  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="f1-nested-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
FAIL, CHECKED = [], [0]


def ok(label, cond, detail=""):
    CHECKED[0] += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def q(tag):
    return f"{{{W}}}{tag}"


def run(script, *argv):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, argv)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=ENV, timeout=600)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def flat(para):
    return para[0][1] if para[0][0] == "cell" else para


def expected(words):
    """Per paragraph: (segments as [(type, text)], accept, reject, struck) from NESTED_SHAPE in one language."""
    out = []
    for i, para in enumerate(MF.NESTED_SHAPE):
        segs, acc, rej, struck = [], "", "", ""
        for x in flat(para):
            items = ([("regular", x[1])] if x[0] == "r" else [("ins", x[1])] if x[0] == "ins"
                     else [("del", x[1])] if x[0] == "del"
                     else [("ins" if k[0] == "k" else "ins_then_del", k[1]) for k in x[1]])
            for typ, key in items:
                t = words[key]
                if segs and segs[-1][0] == typ:
                    segs[-1] = (typ, segs[-1][1] + t)
                else:
                    segs.append((typ, t))
                acc += t if typ in ("regular", "ins") else ""
                rej += t if typ in ("regular", "del") else ""
                # paragraph 5's insertion holds nothing but the deletion: the tidy-up removes it whole
                struck += t if typ == "del" or (typ == "ins_then_del" and i != 5) else ""
        out.append((segs, acc, rej, struck))
    return out


def translate(text, frm, to):
    for k in sorted(frm, key=lambda k: -len(frm[k])):
        text = text.replace(frm[k], to[k])
    return text


def readings(p):
    acc = rej = struck = ""
    for el in p.iter(q("t"), q("delText")):
        up, in_ins, in_del = el.getparent(), False, False
        while up is not None and up is not p:
            in_ins, in_del = in_ins or up.tag == q("ins"), in_del or up.tag == q("del")
            up = up.getparent()
        text = el.text or ""
        if el.tag == q("t") and not in_del:
            acc += text
        if el.tag == q("delText"):
            struck += text
        if not in_ins and (el.tag == q("t") or in_del):
            rej += text
    return acc, rej, struck


def changes(root):
    return [(c.tag, c.get(q("author")), c.get(q("date")), c.get(q("id"))) for c in root.iter(q("ins"), q("del"))]


def direction(label, fixture, frm, to, declare):
    print(f"\n--- {label} ({args.variant}) ---")
    d = TMP / Path(fixture).stem
    d.mkdir()
    src = d / "source.docx"
    shutil.copyfile(ROOT / "tests" / "fixtures" / fixture, src)
    rc, said = run("source_language_markers.py", "--declare", declare[0], d, *declare[1:])
    if rc:
        sys.exit(f"VOID - the declaration failed, rc {rc}:\n{said[-2000:]}")
    notes = d / "paragraphs.json"
    rc, said = run("extract_paragraphs.py", src, notes)
    if not notes.is_file():
        sys.exit(f"VOID - extraction gave no notes, rc {rc}:\n{said[-3000:]}")
    N = json.loads(notes.read_text(encoding="utf-8"))
    want_src, want_out = expected(frm), expected(to)
    if len(N) != len(want_src):
        sys.exit(f"VOID - {len(N)} notes for {len(want_src)} paragraphs")
    for i, (e, (segs, _a, _r, _s)) in enumerate(zip(N, want_src)):
        got = [(s.get("type"), s.get("text")) for s in e.get("tc_segments") or []]
        if any(t == "ins_then_del" for t, _x in segs) or i == 6:
            ok(f"1  paragraph {i}: each struck piece is a segment of its own, in its place", got == segs,
               f"{[t for t, _x in got]} for {[t for t, _x in segs]}")
        e["en"] = translate(e.get("text") or "", frm, to)
        if e.get("deleted_text"):
            e["en_deleted"] = translate(e["deleted_text"], frm, to)
        if e.get("tc_segments"):
            e["en_segments"] = [{"type": s["type"], "en": translate(s["text"], frm, to)} for s in e["tc_segments"]]
    notes.write_bytes(json.dumps(N, ensure_ascii=False, indent=1).encode("utf-8"))
    file_receipt(notes, SCRIPTS.parent)
    out = d / "final" / "word" / "document.xml"
    out.parent.mkdir(parents=True)
    delivered = d / "delivered.docx"
    for step, argv in (("apply", ("apply_translations_textmatch.py", src, notes, out)),
                       ("post_process --fix", ("post_process.py", out, "--fix", "--variant", args.variant,
                                               "--paragraphs", notes)),
                       ("validate_apply --strict", ("validate_apply.py", notes, out, "--strict")),
                       ("repack", ("repack_docx.py", src, out, delivered, "--paragraphs", notes,
                                   "--variant", args.variant))):
        rc, said = run(*argv)
        why = [x.strip() for x in said.splitlines() if "missing" in x or "idx=" in x or "declared" in x][:8]
        ok(f"2  {step} exits 0", rc == 0, " / ".join(why) or said[-900:])
        if rc:
            break
    ok("2  the file is delivered", delivered.is_file())
    before = etree.fromstring(zipfile.ZipFile(src).read("word/document.xml"))
    after = (etree.fromstring(zipfile.ZipFile(delivered).read("word/document.xml")) if delivered.is_file()
             else etree.fromstring(out.read_bytes()) if out.is_file() else etree.Element(q("document")))
    P = list(after.iter(q("p")))
    ok("2  every paragraph is there", len(P) == len(want_out), f"{len(P)} of {len(want_out)}")
    for i, (p, (_s, acc, rej, struck)) in enumerate(zip(P, want_out)):
        a, r, s = readings(p)
        if i in (5, 6):
            ok(f"7  control paragraph {i}: delivered as before, its struck words {'gone' if i == 5 else 'kept'}",
               (a, r, s) == (acc, rej, struck), f"{(a, r, s)!r}")
            continue
        ok(f"3  paragraph {i}: the struck words are the translation", s == struck, f"{s!r} for {struck!r}")
        ok(f"4  paragraph {i}: accepting and rejecting read right", (a, r) == (acc, rej), f"{(a, r)!r}")
    text = " | ".join((t.text or "") for t in after.iter(q("t"), q("delText")))
    left = sorted(k for k, v in frm.items() if len(v.strip()) > 2 and v.strip() in text)
    ok("5  not one piece of the source language is left, all markup shown", not left, f"{left}")
    removed = {c[3] for c in changes(before)} - {c[3] for c in changes(after)}
    keep = [c for c in changes(before) if c[3] not in removed]
    ok("6  every tracked change keeps its author, date and number", keep == changes(after) and len(removed) == 2,
       f"{len(removed)} removed")


direction("Dutch into English", "nested-deletion-nl.docx", MF.NESTED_NL, MF.NESTED_EN, ("dutch",))
direction("English into Dutch", "nested-deletion-en.docx", MF.NESTED_EN, MF.NESTED_NL,
          ("english", "--into", "dutch"))

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED[0]} check(s), {len(FAIL)} failure(s)")
for x in FAIL:
    print(f"    XX  {x}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
