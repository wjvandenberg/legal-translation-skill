# -*- coding: utf-8 -*-
"""DOES THE HEADER SCRIPT'S PHRASE MAP RENDER FURNITURE AS THE CONVENTIONS DO? (sub-step 19.5; E7's script half, F31)

scripts/translate_headers_footers.py carries nine legacy phrase maps (221 entries at 19.5). references/general-legal.md's
furniture conventions (sub-step 19.4) are the home for how furniture is rendered; the maps must follow them, never the
reverse. This test classes every entry of both trees' maps - AGREES (a signature-block label or the dating label,
rendered as the conventions say), NO STATEMENT (a party or officer role, a watermark, a notarial formula, a page word)
or DISAGREES (a rendering a convention's Avoid names) - and fails on any disagreement. A planted entry proves it can.

    uv run python tests/test_header_map_furniture.py          # verdict
    uv run python tests/test_header_map_furniture.py --list   # every entry and its class
"""
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # importing a shipped script must leave no .pyc in a tree
ROOT = Path(__file__).resolve().parents[1]
TREES = ("uk", "us")
# The English the conventions prescribe for a furniture label, and the forms their Avoid cells name.
AGREES = {"Title:", "Title", "Signature:", "Signature", "Name:", "Date:", "Signed at"}
AVOID = {"Dated", "Dated:", "Done at", "Position:", "Position", "Function:", "Function", "Role:", "Role",
         "Capacity:", "Capacity"}
DATING_LABELS = {"Kelt:", "Kelt"}  # a source-side dating label: the execution-line convention governs it

checks, failures = 0, []


def check(ok, label):
    global checks
    checks += 1
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        failures.append(label)


def load(tree):
    path = ROOT / tree / "scripts" / "translate_headers_footers.py"
    spec = importlib.util.spec_from_file_location(f"thf_{tree}", path)
    mod = importlib.util.module_from_spec(spec)
    saved = list(sys.path)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path[:] = saved
    return mod


def classify(maps):
    rows = []
    for lang, m in maps.items():
        for src, en in m.items():
            if en.strip() in AVOID or (src in DATING_LABELS and en.strip() != "Signed at"):
                cls = "DISAGREES"
            elif en.strip() in AGREES:
                cls = "AGREES"
            else:
                cls = "NO STATEMENT"
            rows.append((lang, src, en, cls))
    return rows


for tree in TREES:
    mod = load(tree)
    rows = classify(mod.LANGUAGE_MAPS)
    n = {c: sum(1 for r in rows if r[3] == c) for c in ("AGREES", "NO STATEMENT", "DISAGREES")}
    if "--list" in sys.argv:
        for r in rows:
            print(f"  {tree} {r[3]:<13} {r[0]:<11} {r[1]!r} -> {r[2]!r}")
    print(f"  {tree}: {len(rows)} entries in {len(mod.LANGUAGE_MAPS)} maps - {n}")
    check(len(rows) >= 221 and len(mod.LANGUAGE_MAPS) >= 9,
          f"{tree}: every map read ({len(rows)} entries in {len(mod.LANGUAGE_MAPS)} maps; 221 in 9 at 19.5)")
    check(n["DISAGREES"] == 0, f"{tree}: 0 entries render furniture against the conventions"
          + "".join(f" - {r[0]} {r[1]!r} -> {r[2]!r}" for r in rows if r[3] == "DISAGREES"))
    check(any(r[1] in DATING_LABELS and r[3] == "AGREES" for r in rows),
          f"{tree}: the dating label is in the map and rendered 'Signed at' (the execution-line convention)")

# CONTROL: the pre-19.5 rendering, planted, is caught.
planted = {"hungarian": {"Kelt:": "Dated:"}, "dutch": {"Functie:": "Position:"}}
bad = [r for r in classify(planted) if r[3] == "DISAGREES"]
check(len(bad) == 2, "CONTROL: a planted 'Dated:' and a planted 'Position:' are both caught")

print(f"\nHEADER MAP FURNITURE: {checks} check(s), {len(failures)} failure(s)")
sys.exit(1 if failures else 0)
