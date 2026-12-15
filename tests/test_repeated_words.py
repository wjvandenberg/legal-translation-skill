# -*- coding: utf-8 -*-
"""TWO FILL-IN BLANKS ARE NOT A REPEATED WORD, AND THE JOURNAL IS NO PROOF AN EDIT WAS RIGHT
(phase 3, sub-step 3.18; registers B11 and C33).

post_process's duplicates pass deleted one of two equal date blanks, and a word a kept French or Dutch quotation
rightly says twice; quality_check counted the same; and validate_apply --delivered, which applies the change journal to
the declaration, called the damaged paragraph EXACT. Every text below is invented.

    uv run --with lxml python tests/test_repeated_words.py
    uv run --with lxml python tests/test_repeated_words.py --variant us
"""
import argparse
import contextlib
import inspect
import io
import json
import sys
import tempfile
from pathlib import Path

from lxml import etree

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--variant", default="uk", choices=("uk", "us"))
VARIANT = ap.parse_args().variant
sys.path.insert(0, str(ROOT / VARIANT / "scripts"))
import post_process as PP  # noqa: E402
import quality_check as QC  # noqa: E402
import validate_apply as VA  # noqa: E402

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
TMP = tempfile.TemporaryDirectory(prefix="repeated-words-")
checked, failed = 0, []


def ok(label, cond, detail=""):
    global checked
    checked += 1
    print(("  OK   " if cond else "  XX   ") + label + (f"   {detail}" if not cond else ""))
    if not cond:
        failed.append(label)


def doc(*paras):
    """Each paragraph a list of run texts; "\\t" alone is a run holding a tab."""
    body = "".join("<w:p>" + "".join("<w:r><w:tab/></w:r>" if x == "\t" else
                                     f'<w:r><w:t xml:space="preserve">{x}</w:t></w:r>' for x in p) + "</w:p>"
                   for p in paras)
    return f'<w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>'


def texts(path):
    return ["".join(t.text or "" for t in p.iter(f"{{{W}}}t")) for p in etree.parse(str(path)).iter(f"{{{W}}}p")]


def run(name, notes, *paras):
    """Step 6 on a workdir of its own; returns (its folder, paragraph texts after, what it printed)."""
    d = Path(TMP.name) / name
    (d / "final" / "word").mkdir(parents=True)
    x = d / "final" / "word" / "document.xml"
    x.write_text(doc(*paras), encoding="utf-8", newline="\n")
    (d / "paragraphs.json").write_text(json.dumps(
        [dict(n, idx=i) for i, n in enumerate(notes)], ensure_ascii=False), encoding="utf-8")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            PP.post_process(str(x), variant=VARIANT)
        except RuntimeError as exc:
            print("BLOCKED", exc)
    return d, texts(x), out.getvalue()


def counted(d, notes):
    root = etree.parse(str(d / "final" / "word" / "document.xml")).getroot()
    if "source_data" in inspect.signature(QC.check_duplicates).parameters:
        return QC.check_duplicates(root, False, notes)
    return QC.check_duplicates(root, False)


def delivered(d, paras):
    """--delivered's report on these delivered paragraphs, with the workdir's journal."""
    x, rep = d / "deliv.xml", d / "rep.json"
    x.write_text(doc(*paras), encoding="utf-8", newline="\n")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = VA.check_delivered(str(d / "paragraphs.json"), str(x), strict=True, report_json=str(rep))
    return rc, json.loads(rep.read_text(encoding="utf-8")), out.getvalue()


def n(src, en):
    return {"text": src, "en": en}


BLANKS = "Signed on ______ ______ at Riverton"
KEPT = "The clause reads: nous nous engageons, and die die is meant"
notes = [n("Getekend op ______ ______ te Riverton", BLANKS),
         n("Het beding luidt: nous nous engageons, en die die bedoeld is", KEPT),
         n("Post 1250 1250", "Item 1250 1250"),
         n("Zij zei dat dat besluit vaststaat", "She said that that decision stands"),
         n("Koper\tKoper", "Buyer\tBuyer"),
         n("De de", "The seller pays the the price"),
         n("De koopsom", "The price is the price"), n("Drie", "Pay the sum")]
d, after, out = run("pass", notes, [BLANKS], [KEPT], ["Item 1250 1250"], ["She said that that decision stands"],
                    ["Buyer", "\t", "Buyer"], ["The seller pays the the price"], ["The price is the ", "the price"],
                    ["Pay the ", "the", " the sum"])
ok("two equal fill-in blanks stay two", after[0] == BLANKS, after[0])
ok("a word a kept quotation says twice, as the source does, stays", after[1] == KEPT, after[1])
ok("two equal figures stay two", after[2] == "Item 1250 1250", after[2])
ok("'that that' stays, as quality_check has always allowed", after[3].count("that") == 2, after[3])
ok("one word in two columns stays in both", after[4] == "BuyerBuyer", after[4])
ok("a doubled word of ours is still removed, within one element", after[5] == "The seller pays the price", after[5])
ok("and across two", after[6].split() == "The price is the price".split(), after[6])
ok("and one said three times, across three", after[7].split() == ["Pay", "the", "sum"], after[7])
journal = json.loads((d / "post_process_journal.json").read_text(encoding="utf-8"))
kept = [(x["para"], x["count"]) for x in journal["detections"] if x["pass"] == "duplicates"]
ok("what was kept is reported in the journal, by paragraph", sorted(kept) == [(1, 1), (1, 1), (3, 1)], str(kept))
ok("and on screen", "duplicates left 3 repeated word(s) AS WRITTEN" in out)
d2, _a, _o = run("no notes", [], ["Pay ______ ______ now"])
(d2 / "paragraphs.json").unlink()
ok("with no notes at all, blanks are still not words", texts(d2 / "final/word/document.xml") == ["Pay ______ ______ now"])

print("\nquality_check, the same rule")
good = Path(TMP.name) / "qc"
(good / "final" / "word").mkdir(parents=True)
x = good / "final" / "word" / "document.xml"
x.write_text(doc([BLANKS], [KEPT], ["Buyer", "\t", "Buyer"], ["that ", "that day"]), encoding="utf-8")
ok("blanks, a source repetition, two columns and 'that that' count nothing", counted(good, notes[:5]) == [],
   str(counted(good, notes[:5])))
x.write_text(doc(["The seller pays the the price"], ["for the ", "the price"]), encoding="utf-8")
ok("a doubled word of ours is still counted, within and across", len(counted(good, notes[:5])) == 2,
   str(counted(good, notes[:5])))
x.write_text(doc([KEPT]), encoding="utf-8")
ok("without the source text a repetition is counted as before", len(counted(good, None)) == 2, str(counted(good, None)))

print("\nthe delivered check and the journal")


def journalled(name, note, before, after, pass_name):
    """A journal saying `pass_name` turned `before` into `after`, and a delivery holding `after`."""
    w = Path(TMP.name) / name
    w.mkdir()
    (w / "paragraphs.json").write_text(json.dumps([dict(note, idx=40), dict(n("Slot", "The end"), idx=41)]),
                                       encoding="utf-8")
    (w / "post_process_journal.json").write_text(json.dumps({"schema": "post-process-journal/3", "stages": [
        {"stage": "passes", "edits": [{"pass": pass_name, "elem": 0, "para": 0, "before": before, "after": after}],
         "paragraphs": [{"para": 0, "before": before, "after": after}]}]}), encoding="utf-8")
    return delivered(w, [[after], ["The end"]])


rc, rep, out = journalled("blank lost", notes[0], BLANKS, "Signed on ______ at Riverton", "duplicates")
ok("a blank a pass deleted, which the source holds, is a blocking finding",
   rc == 1 and [(f["idx"], f["class"]) for f in rep["findings"]] == [(40, "changed")], f"rc={rc} {rep['findings']}")
rc, rep, _o = journalled("figure lost", n("Op 12 mei", "On 12 May"), "On 12 May", "On May", "terminology")
ok("so is a figure", rc == 1 and len(rep["findings"]) == 1, f"rc={rc} {rep['findings']}")
rc, rep, _o = journalled("word lost", notes[1], KEPT, KEPT.replace("nous nous", "nous"), "duplicates")
ok("so is a word the source says twice", rc == 1 and len(rep["findings"]) == 1, f"rc={rc} {rep['findings']}")
rc, rep, _o = journalled("lost after apply", notes[0], BLANKS + " ", "Signed on ______ at Riverton ", "duplicates")
ok("and one on a paragraph apply had already changed", rc == 1 and any(f["blocking"] for f in rep["findings"]),
   f"rc={rc} {rep['findings']}")
rc, rep, out = journalled("fair edit", notes[5], notes[5]["en"], "The seller pays the price", "duplicates")
ok("a fair edit still passes", rc == 0 and rep["findings"] == [], f"rc={rc} {rep['findings']}")
ok("and is named for a look: the pass and the paragraph", rep.get("journalled") == {"duplicates": [40]}
   and "look at each (C33): duplicates idx 40" in out, str(rep.get("journalled")))

TMP.cleanup()
print(f"\n{checked} check(s), {len(failed)} failure(s)" + "".join(f"\n  FAIL  {x}" for x in failed))
sys.exit(1 if failed else 0)
