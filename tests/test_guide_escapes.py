# -*- coding: utf-8 -*-
"""TESTS FOR THE TRANSLATION GUIDE'S ZERO-WIDTH SPACES, written as the JSON code (PLAN-2-step-b.md, section 3.22,
sub-step 22.3; Wouter's Q14 of 2026-12-09, "Visible code + test").

Skill Step 4's Rule 1 teaches the translator to write U+200B beside a tracked change; until 22.3 the guide's 13
worked examples held the invisible character itself, which the listing site flags as hidden content. They now hold
the six visible characters of the JSON escape, which the JSON reader apply uses turns into the very same character.
This suite proves the examples' MEANING unchanged: every line of skill-docs/04-translate.md that held the character
before 22.3 (commit f834f5b, pinned) still stands, byte for byte but for the escape, and each double-quoted string on
it, decoded as JSON, equals the old one. Since 2026-12-16 it judges those lines and not the whole guide, whose other text
phase 3 rewrote; a line added with the escape must be declared here. And the guide must hold no U+200B at all. A mutated example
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


def compare(old, new, added=()):
    """(lines with the escape, mismatches). Every line of the old guide that held the character must stand in the new
    one, in the old order, with the six visible characters in its place and nothing else changed, each quoted string
    on it decoding as JSON to the old string. Any other line with the escape must be one of `added`, each once."""
    want = [a for a in old.split("\n") if ZW in a]
    got = [b for b in new.split("\n") if ESC in b]
    bad, left = [], list(got)
    for n in added:
        if left.count(n) == 1:
            left.remove(n)
        else:
            bad.append("a declared addition is not there once")
    if [a.replace(ZW, ESC) for a in want] != left:
        bad.append("an example changed, is gone, moved, or is not declared")
    for a, b in zip(want, left):
        try:
            if [json.loads(s) for s in STRING.findall(b)] != [s[1:-1] for s in STRING.findall(a)]:
                bad.append("a string decodes to a different one")
        except ValueError:
            bad.append("a string does not decode")
    return len(got), bad


REWORD = ("MW on the Commercial Operation Date", "MW on the Commissioning Date")
# THE LINES ADDED SINCE, each declared (phase 3's sub-step 3.26, register F55): the renumbered-heading example, which had
# no separator at its seam, and the sentence that says why it has one.
ADDED = {tree: ['  {"type": "ins",     "en": "%s 13%s"},' % (word, ESC), '  {"type": "del",     "en": "%s%s 12"},' % (ESC, word),
                "The zero-width space (`%s`) on each side of the seam is Rule 1 of the sub-appendix below: where an" % ESC]
         for tree, word in (("uk", "Clause"), ("us", "Section"))}
for tree in ("uk", "us"):
    old, new = show(f"{BEFORE}:{tree}/{GUIDE}"), show(f":{tree}/{GUIDE}")
    ok(f"{tree}: the one declared reword is present once, and nothing else was reworded",
       old.count(REWORD[0]) == 1 and new.count(REWORD[1]) == 1 and REWORD[0] not in new)
    old = old.replace(REWORD[0], REWORD[1])
    ok(f"{tree}: the guide before 22.3 held {old.count(ZW)} U+200B (13 expected), the index holds {new.count(ZW)}",
       old.count(ZW) == 13 and new.count(ZW) == 0)
    lines, bad = compare(old, new, ADDED[tree])
    ok(f"{tree}: {new.count(ESC)} escapes on {lines} lines: the old 13 examples byte for byte, and the {len(ADDED[tree])} "
       f"declared additions ({len(bad)} mismatch(es))", not bad and new.count(ESC) == 13 + len(ADDED[tree]) and lines > 0)
    mut = new.replace(ESC + '"', BS + 'u200C"', 1)
    ok(f"{tree}: a mutated example (one escape changed) is caught", bool(compare(old, mut, ADDED[tree])[1]))
    ok(f"{tree}: an addition nobody declared is caught", bool(compare(old, new + "\n" + ESC, ADDED[tree])[1]))

print(f"GUIDE ESCAPES: {CHECKED} check(s), {len(FAILED)} failure(s)")
sys.exit(1 if FAILED else 0)
