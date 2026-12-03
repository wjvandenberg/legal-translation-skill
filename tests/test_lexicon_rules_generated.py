# -*- coding: utf-8 -*-
"""DO THE SCAN'S RULES STILL SAY WHAT THE LEXICON ROWS SAY? (sub-step 19.3; register E13's data half, E14)

tools/gen_lexicon_rules.py writes each tree's rule table in scripts/lexicon_compliance.py from the Avoid rows of the
lexicons. This test re-runs it in memory and fails on any difference - a row edited without the table, or the table
edited by hand - and proves the generated rules lost nothing: every phrase each of the 45 literal rules matched at
d516f29, frozen below from that commit's patterns, must still fire on the same rule. The five hand-kept rules must
sit at their places. Two controls prove the test can fail.

    uv run python tests/test_lexicon_rules_generated.py
"""
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # importing a shipped script must leave no .pyc in a tree (register I-18's family)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gen_lexicon_rules as gen  # noqa: E402

HAND = {12: "signature-label", 13: "article-n", 38: "positive-marker-equal-footing",
        44: "spanish-heading-notification", 45: "spanish-heading-communication"}
ANCHORED = {10, 39, 47}  # a label alone on its line, a look-ahead, a heading: tested as the whole text only

# Every phrase the d516f29 pattern of each literal rule matched, fully expanded (temp/s1203_frozen.py, each phrase
# proved against that pattern when it was frozen). NEVER regenerate this from the current table.
FROZEN = {
    'uk': {
        0: ['the present agreement', 'the present contract', 'the present deed'],
        1: ['this present agreement', 'this present contract', 'this present deed'],
        2: ['authenticating signature'],
        3: ['representative acting on behalf of the'],
        4: ['duly invested with necessary power', 'duly invested with necessary powers', 'duly invested with power', 'duly invested with powers', 'duly invested with the necessary power', 'duly invested with the necessary powers', 'duly invested with the power', 'duly invested with the powers'],
        5: ['endowed with necessary power', 'endowed with necessary powers', 'endowed with the necessary power', 'endowed with the necessary powers'],
        6: ['on the basis of and pursuant to'],
        7: ['bearing the date of'],
        8: ['in the name and on behalf of'],
        9: ['assets existing and future', 'plants existing and future', 'receivables existing and future'],
        10: ['applicant organisation:'],
        11: ['for the grant application entitled'],
        14: ['framework condition', 'framework conditions'],
        15: ['in more concrete terms'],
        16: ['environs fund'],
        17: ['acceptance by the environs'],
        18: ['wind park'],
        19: ['sun park'],
        20: ['ground rights'],
        21: ['ground owner', 'ground owners'],
        22: ['net connection'],
        23: ['behaviour code'],
        24: ['striking shadow'],
        25: ['support base'],
        26: ['landscape insertion'],
        27: ['group society'],
        28: ['legally domiciled at', 'legally established at', 'statutorily domiciled at', 'statutorily established at'],
        29: ['legally validly represented'],
        30: ['putting in default'],
        31: ['suspensive condition', 'suspensive conditions'],
        32: ['resolutive condition', 'resolutive conditions'],
        33: ['solidarily liable'],
        34: ['intent or gross fault'],
        35: ['equivalent partner'],
        36: ['concurrent activities'],
        37: ['approach plan'],
        39: ['legislative changes'],
        40: ['financing institution', 'financing institutions'],
        41: ['penalties for delay'],
        42: ['definitive project'],
        43: ['executive project'],
        46: ['Spanish common law'],
        47: ['RECITE'],
        48: ['for a single effect'],
        49: ['shall be endeavoured to be'],
    },
    'us': {
        0: ['the present agreement', 'the present contract', 'the present deed'],
        1: ['this present agreement', 'this present contract', 'this present deed'],
        2: ['authenticating signature'],
        3: ['representative acting on behalf of the'],
        4: ['duly invested with necessary power', 'duly invested with necessary powers', 'duly invested with power', 'duly invested with powers', 'duly invested with the necessary power', 'duly invested with the necessary powers', 'duly invested with the power', 'duly invested with the powers'],
        5: ['endowed with necessary power', 'endowed with necessary powers', 'endowed with the necessary power', 'endowed with the necessary powers'],
        6: ['on the basis of and pursuant to'],
        7: ['bearing the date of'],
        8: ['in the name and on behalf of'],
        9: ['assets existing and future', 'plants existing and future', 'receivables existing and future'],
        10: ['applicant organisation:', 'applicant organization:'],
        11: ['for the grant application entitled'],
        14: ['framework condition', 'framework conditions'],
        15: ['in more concrete terms'],
        16: ['environs fund'],
        17: ['acceptance by the environs'],
        18: ['wind park'],
        19: ['sun park'],
        20: ['ground rights'],
        21: ['ground owner', 'ground owners'],
        22: ['net connection'],
        23: ['behavior code', 'behaviour code'],
        24: ['striking shadow'],
        25: ['support base'],
        26: ['landscape insertion'],
        27: ['group society'],
        28: ['legally domiciled at', 'legally established at', 'statutorily domiciled at', 'statutorily established at'],
        29: ['legally validly represented'],
        30: ['putting in default'],
        31: ['suspensive condition', 'suspensive conditions'],
        32: ['resolutive condition', 'resolutive conditions'],
        33: ['solidarily liable'],
        34: ['intent or gross fault'],
        35: ['equivalent partner'],
        36: ['concurrent activities'],
        37: ['approach plan'],
        39: ['legislative changes'],
        40: ['financing institution', 'financing institutions'],
        41: ['penalties for delay'],
        42: ['definitive project'],
        43: ['executive project'],
        46: ['Spanish common law'],
        47: ['RECITE'],
        48: ['for a single effect'],
        49: ['shall be endeavored to be', 'shall be endeavoured to be'],
    },
}

checks, failures = 0, []


def check(ok, label):
    global checks
    checks += 1
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        failures.append(label)


def load(tree):
    path = ROOT / tree / "scripts" / "lexicon_compliance.py"
    spec = importlib.util.spec_from_file_location(f"lexicon_compliance_{tree}", path)
    mod = importlib.util.module_from_spec(spec)
    saved = list(sys.path)
    sys.modules.pop("source_language_markers", None)  # each tree imports its OWN sibling, never the other's
    spec.loader.exec_module(mod)
    sys.path[:] = saved
    return mod


for tree in gen.TREES:
    now, want, report = gen.expected(tree)
    check(now == want, f"{tree}: the shipped table is exactly what the rows generate")
    check(gen.build(tree) == gen.build(tree), f"{tree}: the generation is byte-stable (two runs, the same lines)")
    mod = load(tree)
    check(len(mod.RULES) == 50, f"{tree}: 50 rules, as at d516f29 ({len(mod.RULES)})")
    for i, key in HAND.items():
        check(mod.RULES[i] is mod._HAND_KEPT[key], f"{tree}: rule {i} is the hand-kept '{key}'")
    lost = []
    for i, phrases in FROZEN[tree].items():
        rx = mod.RULES[i][1]
        for p in phrases:
            texts = [p] if i in ANCHORED else [p, f"Under this clause, {p} applies."]
            lost += [f"rule {i}: {t!r}" for t in texts if not rx.search(t)]
    n = sum(len(v) for v in FROZEN[tree].values())
    check(not lost and len(FROZEN[tree]) == 45,
          f"{tree}: 45 of 45 literal rules still fire on all {n} phrases frozen from d516f29" + (f" - LOST {lost}" if lost else ""))

# CONTROL 1 - the agreement check can fail: a row whose Avoid cell lost one phrase must generate a different table.
real = gen.find_row


def drop_one(tree, file, key):
    path, ln, cells, cell = real(tree, file, key)
    if file == "general-legal.md" and key == ("Self-reference",):
        cell = cell.replace('"the present deed", ', "")
    return path, ln, cells, cell


gen.find_row = drop_one
try:
    now, want, _ = gen.expected("uk")
    red, how = now != want, "the table differs"
except gen.SpecError as exc:  # a phrase a rule's 'take' list names, gone from its row: the generator refuses
    red, how = True, f"the generator refuses ({exc})"
finally:
    gen.find_row = real
check(red, f"CONTROL: a phrase removed from a row turns the agreement check red - {how}")
# CONTROL 2 - the frozen check can fail: the rule rebuilt without that phrase no longer fires on it.
rx = "(?:" + "|".join(gen.phrase_regex(p) for p in ["the present agreement", "the present contract"]) + ")"
import re  # noqa: E402

check(not re.search(rx, "the present deed", re.I), "CONTROL: a rule missing a frozen phrase does not fire on it")

print(f"\nLEXICON RULES GENERATED: {checks} check(s), {len(failures)} failure(s)")
sys.exit(1 if failures else 0)
