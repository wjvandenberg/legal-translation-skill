# -*- coding: utf-8 -*-
"""TESTS FOR THE TRANSLATION GUIDE'S ZERO-WIDTH SPACES, written as the JSON code (PLAN-2-step-b.md, section 3.22,
sub-step 22.3; Wouter's Q14 of 2026-12-09, "Visible code + test").

Skill Step 4's Rule 1 teaches the translator to write U+200B beside a tracked change; until 22.3 the guide's 13
worked examples held the invisible character itself, which the listing site flags as hidden content. They now hold
the six visible characters of the JSON escape, which the JSON reader apply uses turns into the very same character.
This suite proves the examples' MEANING unchanged: on every line of skill-docs/04-translate.md that holds the
escape, each double-quoted string, decoded as JSON, must equal - byte for byte - the string on the same line of the
guide as it stood before 22.3 (commit f834f5b, pinned). And the guide must hold no U+200B at all. A mutated example
(one escape changed) must fail: the suite proves that on a copy in memory. ONE DECLARED REWORD: the same pull request
wrote "Commercial Operation Date" in one example as "Commissioning Date" - the commit gate reads three capitalised
words on an added tree line as a personal name, and the house answer is to reword, never loosen the check (Q27 of
2026-12-11); the example teaches the spacing around a tracked change, not the term. It is applied to the old text
before comparing, and asserted to be the only reword.

    uv run python tests/test_guide_escapes.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
BEFORE = "f834f5b"          # main just before sub-step 22.3: the guide with the literal characters
GUIDE = "skill-docs/04-translate.md"
ZW, BS = chr(0x200B), chr(92)
ESC = BS + "u200B"
STRING = re.compile(r'"(?:[^"' + re.escape(BS) + r']|' + re.escape(BS) + r'.)*"')
CHECKED, FAILED = 0, []


def ok(label, cond):
    global CHECKED
    CHECKED += 1
    print("  %s  %s" % ("PASS" if cond else "FAIL", label))
    if not cond:
        FAILED.append(label)


def show(spec):
    return subprocess.run(["git", "show", spec], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")


def compare(old, new):
    """(lines with the escape, mismatches): each quoted string on an escape line, JSON-decoded, equal to the old."""
    o, n = old.split("\n"), new.split("\n")
    if len(o) != len(n):
        return 0, ["line count differs"]
    lines, bad = 0, []
    for i, (a, b) in enumerate(zip(o, n), 1):
        if ESC not in b:
            if a != b:
                bad.append(f"line {i}: changed without an escape")
            continue
        lines += 1
        try:
            got = [json.loads(s) for s in STRING.findall(b)]
            want = [s[1:-1] for s in STRING.findall(a)]
        except ValueError:
            bad.append(f"line {i}: a string does not decode")
            continue
        if got != want:
            bad.append(f"line {i}: decodes to a different string")
    return lines, bad


REWORD = ("MW on the Commercial Operation Date", "MW on the Commissioning Date")
for tree in ("uk", "us"):
    old, new = show(f"{BEFORE}:{tree}/{GUIDE}"), show(f":{tree}/{GUIDE}")
    ok(f"{tree}: the one declared reword is present once, and nothing else was reworded",
       old.count(REWORD[0]) == 1 and new.count(REWORD[1]) == 1 and REWORD[0] not in new)
    old = old.replace(REWORD[0], REWORD[1])
    ok(f"{tree}: the guide before 22.3 held {old.count(ZW)} U+200B (13 expected), the index holds {new.count(ZW)}",
       old.count(ZW) == 13 and new.count(ZW) == 0)
    lines, bad = compare(old, new)
    ok(f"{tree}: {new.count(ESC)} escapes on {lines} lines, every quoted string decoding to the old one byte for byte"
       f" ({len(bad)} mismatch(es))", not bad and new.count(ESC) == 13 and lines > 0)
    mut = new.replace(ESC + '"', BS + 'u200C"', 1)
    ok(f"{tree}: a mutated example (one escape changed) is caught", bool(compare(old, mut)[1]))
    ok(f"{tree}: the size moved by exactly 3 bytes an escape, the reword's own bytes apart",
       len(new.encode("utf-8")) - len(old.encode("utf-8")) == 3 * 13)

print(f"GUIDE ESCAPES: {CHECKED} check(s), {len(FAILED)} failure(s)")
sys.exit(1 if FAILED else 0)
