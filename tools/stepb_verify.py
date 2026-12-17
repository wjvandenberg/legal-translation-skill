#!/usr/bin/env python3
"""
Step B — measurement pass 2: VERIFICATION PASS A of the brief's three passes.

"does every proposal cite recorded failures that exist and say what is claimed"

For every claim PLAN-2-step-b.md will make, this asserts:
  - the register row exists
  - the row's own text contains the substring the claim rests on
It also holds the consequence-group and option assignment maps, and proves
every one of the 160 skill findings is assigned exactly once to a consequence
group and to at least one option — the traceability appendix is EMITTED from
here rather than typed, so it cannot drift from the register.

Run:  uv run python tools/stepb_verify.py            (checks)
      uv run python tools/stepb_verify.py --appendix  (emit the appendix tables)
"""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import sys as _sys
# A committed tool must not depend on the terminal codepage: on Windows a redirected
# stdout defaults to cp1252 and a UnicodeEncodeError reads to the caller as a FAILED
# check rather than a crashed one. See tests/run_tests.py, which pays for this lesson.
# hasattr: this module is IMPORTED by stepb_audit.py under redirect_stdout(StringIO),
# and StringIO has no .reconfigure. The unguarded version crashed the importer -- a
# fix that broke a second caller, which is the shape this project keeps logging.
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")


ROOT = Path(__file__).resolve().parent.parent
reg = (ROOT / "evidence/REGISTER-findings.md").read_text(encoding="utf-8")
a3 = (ROOT / "evidence/EVIDENCE-a3-structure.md").read_text(encoding="utf-8")

FAIL = []

# ------------------------------------------------------------------ row parse
ID_RE = re.compile(r"^\|\s*(?:\*\*)?([A-Z]{1,2}-?\d{1,2}[a-z]?)(?:\*\*)?\s*\|")
SECT_RE = re.compile(r"^#{2,3}\s+(.*)$")
rows, order, section = {}, [], None
for ln, line in enumerate(reg.splitlines(), 1):
    m = SECT_RE.match(line)
    if m:
        section = m.group(1).strip(); continue
    m = ID_RE.match(line)
    if not m:
        continue
    fid = m.group(1)
    rows[fid] = dict(section=section, text=line, line=ln,
                     sev=line.strip().strip("|").split("|")[-1].replace("*", "").strip())
    order.append(fid)

def sect(frag):
    return [f for f in order if rows[f]["section"] and frag.lower() in rows[f]["section"].lower()]

POSITIVES = set(sect("Positives to preserve"))
INSTR = set(sect("Measurement-instrument defects"))
SINGLE = set(sect("Unclustered / single-instance"))
SKILL = [f for f in order if f not in POSITIVES and f not in INSTR]      # 160

# --------------------------------------------------- the stale-cell check, fixed
print("=== A0. The Clusters table's cluster-A verdict cell (4-column table only) ===")
clu = re.search(r"^## Clusters \(root causes\)\s*$(.*?)^\*\*Cluster A is", reg, re.S | re.M)
arow = re.search(r"^\|\s*\*\*A\*\*\s*\|(.*)$", clu.group(1), re.M) if clu else None
if arow:
    cells = [c.strip() for c in arow.group(1).strip().strip("|").split("|")]
    print(f"  cells: {len(cells)} -> verdict = {cells[-1]!r}")
    # Corrected 2026-08-05 under decision 5: the cell used to assert the fix A3 retired.
    # This now asserts the CORRECTION is in place, and that the retired wording is quoted
    # inside it so the record of what it used to say survives.
    fixed = cells[-1].startswith("**NO — TWO fixes") and "matched source run" in cells[-1]
    print(f"  [{'OK ' if fixed else 'FAIL'}] the corrected verdict is in place, with the retired "
          f"wording quoted inside it: {fixed}")
    if not fixed:
        FAIL.append("cluster-A verdict cell is not in its corrected state")
else:
    print("  [FAIL] could not isolate the Clusters table"); FAIL.append("clusters table")

# ------------------------------------------------------------------ CLAIMS
# (row id, substring that must be present in that row, what the analysis says)
CLAIMS = [
 ("C1",  "compares TOKEN SETS",                    "the strictest gate compares sets of words"),
 ("C1",  "polices only MISSING tokens",            "it never polices extra tokens"),
 ("C3",  "no `sys.exit`",                          "the mandatory quality gate cannot fail the run"),
 ("C3",  "OVERALL: PASS",                          "the audit certified a document with QC issues"),
 ("C5",  "does not exist",                         "Hard Rule 3 describes a gate that is not there"),
 ("C18", "from the FINAL `document.xml`",          "the proposed gate reads the delivered file"),
 ("C18", "THIS ROW'S FIX DOES NOT CLOSE THAT ONE", "C18's fix leaves the extraction half open"),
 ("C28", "AT EXTRACTION",                          "loss introduced at extraction is invisible"),
 ("C28", "1,547 characters",                       "the skill documents this class costing real content"),
 ("C23", "A CORRUPT DELIVERABLE EXITS 0",                                "a corrupt deliverable exits 0"),
 ("C23", "no temp-then-rename",                    "the deliverable is written in place"),
 ("C27", "no test file",                           "nothing exists to make a check fail"),
 ("C19", "CANNOT CARRY",                           "repack has no route for the glossary part"),
 ("C12", "namelist()",                             "the skill Step 2 aux check is an inventory test"),
 ("A1",  "the pointer is gone",                    "footnote anchors deleted, aux part intact"),
 ("A2",  "28 → 14",                           "half the comment anchors destroyed on one document"),
 ("A2",  "ONLY ONE OF THE FOUR WAS MECHANISM A-i", "D08's loss was one apply's, three strip_noop's"),
 ("B10", "is never removed whole",             "a wrapper carrying an anchor is not a no-op"),
 ("G13", "SIX RENDERINGS",                     "the lexicons' own renderings fail skill Step 9"),
 ("B10", "13 → 10",                            "today's pipeline still loses three of D08's anchors"),
 ("A16", "UNTRANSLATED SOURCE TEXT ON PAGE ONE",   "a content control stranded source text on page 1"),
 ("A19", "THIRD container",                        "graphic metadata is the third unenumerated container"),
 ("A3",  "80→10 tab characters",              "a 40-entry table of contents flattened"),
 ("A8",  "34 → 1",                            "33 hyperlinks destroyed in the same paragraphs"),
 ("A9",  "TWICE",                                  "cross-reference fields print twice"),
 ("A12", "b=0` runs 0 → 694",                 "apply switches style-borne bold off"),
 ("A17", "`w:rStyle`",                             "character-style bold is invisible to the data contract"),
 ("A18", "FIRST TEXT-BEARING RUN THAT HAS AN EXPLICIT `rPr`", "the template is the deviant run"),
 ("A18", "SPREAD",                                 "a property can spread, not only vanish"),
 ("A14", "MORE THAN ONE property state",           "mixed-state paragraphs are the predicate"),
 ("A11", "hardcoded",                              "apply discards authored spans on subheaders"),
 ("A10", "ONE BOOLEAN",                            "en_runs is read for one boolean on TC paragraphs"),
 ("B1",  "38 ITALIC SPANS",                        "post_process destroyed 38 italic spans, isolated"),
 ("B2",  "statutory",                              "a statutory citation rewritten to an internal one"),
 ("B3",  "content-bearing",                        "punctuation-only edits deleted as noise"),
 ("B7",  "BLANK PAGE",                             "a page break imposed where the source had none"),
 ("D1",  "leading tab runs",                        "signature blocks positioned by tab runs collapse"),
 ("D4",  "11 ideographic spaces",                  "width-bearing padding preserved by count"),
 ("D5",  "three consecutive empty paragraphs",     "a hand-made page break rendered inert"),
 ("D2",  "91.8",                                   "justification stretched a line to 91.8pt gaps"),
 ("E7",  "NO LEXICON ROW EXISTS",                          "the execution line has no row in any language"),
 ("E7",  "Signed at",                              "the rendering is decided"),
 ("E8",  "zero hits",                              "the section symbol is addressed nowhere"),
 ("E13", "6 OF 1,656",                             "Avoid exists in 6 of 1,656 sub-lexicon tables"),
 ("E13", "FIVE SEPARATE MANDATORY INSTRUCTIONS",   "five instructions depend on that field"),
 ("E14", "POINTS AT ROWS THAT DO NOT EXIST",                           "the remediation route points at absent rows"),
 ("F22", "CONTRADICTS ITSELF",                     "rule 3 contradicts itself"),
 ("F23", "FIVE",                                   "the validator count is stated five ways"),
 ("F28", "THE SKILL STEP 9 CLOSED LOOP",                      "skill Step 9's requirement cannot be met"),
 ("F35", "CANNOT BOTH BE OBEYED",                  "two mandatory rules collide on one observable"),
 ("F36", "unreachable",                            "documented exit codes are wrong in both directions"),
 ("F37", "xml.etree.ElementTree",                  "the always-loaded file misdescribes the parser"),
 ("F38", "is and strongly recommended",            "an automated edit broke fourteen sentences"),
 ("F12", "CIRCULAR",                               "the admission gate cannot be operated as written"),
 ("F17", "decimal separator",                      "no rule for numeric locale"),
 ("F20", "TELLS THE OPERATOR TO DESTROY THE WORK",                       "skill Step 11b tells the operator to strip the revisions"),
 ("F27", "en.strip()",                             "one line destroys boundary tabs and breaks"),
 ("F31", "221-ENTRY",                              "221 furniture phrases are locked in a script"),
 ("G6",  "9 warnings, 9 false positives",          "nine warnings, none real, on one document"),
 ("G7",  "zero true positives",                    "the retention check has no true positives"),
 ("H1",  "four different answers",                 "five components give four answers"),
 ("H4",  "150",                                    "the ratio check skips paragraphs under 150 chars"),
 ("J1",  "unsearchable",                           "ZWSP made a defined term unsearchable"),
 ("K1",  "actively discourages",                   "the wording discourages doubting a gate"),
 ("K3",  "RECEIVES THE DOCUMENT",                  "no failure path addresses the recipient"),
 ("L2",  "146 paragraphs earlier",                 "the detector locked on 146 paragraphs early"),
 ("L4",  "NO SKILL STEP 7 CHECK",                  "the diligence audit has no skill Step 7 check"),
 ("L6",  "SILENTLY DISABLES",                      "the detector disables the only formatting gate"),
 ("L1",  "unreachable by construction",            "skill Step 7 breaks skill Step 9"),
 ("S1",  "THREE different wrong answers",          "four scripts, three wrong languages, all CLEAN"),
 ("M1",  "structural blindness entirely intact",   "conversion loss is invisible to every later step"),
 ("N1",  "smartTag",                               "smartTag is a second unenumerated container"),
 ("U1",  "FOURTH INSTANCE",                        "variant drift reached a function signature"),
 ("V1",  "37 rules",                               "the default tree runs the smaller spelling tables"),
 ("V2",  "NOTHING ANYWHERE STATES",                "no parity mechanism is claimed anywhere"),
 ("W1",  "55,466",                                 "the only observed truncation position"),
 ("W2",  "177 OF 198",                             "the row's own headline figure (corrected in-text to 178)"),
 ("W3",  "DOWNGRADED TO A PRINTED WARNING",        "exit 3 is downgraded inside apply"),
 ("W4",  "AFTER THE WORK",                         "the truncation guard runs after the work"),
 ("X1",  "UNARGUABLE and DISCERNING",              "unarguable is not discerning"),
 ("X5",  "CANNOT BE OPERATED AS DOCUMENTED",                     "the praised gate cannot be operated as documented"),
 ("T6",  "stops mattering",                        "fix the defects and batch position stops mattering"),
 ("P4",  "35-paragraph cap is correctly calibrated","the cap must not be raised"),
 ("P11", "refused to reorder",                     "the term-sanity guard turned corruption into a no-op"),
 ("P23", "deterministic",                          "the pipeline is mechanically deterministic"),
 ("P27", "thirteen properties",                    "thirteen construction positives to regress against"),
 ("P16", "zero calques",                           "the no-sub-lexicon document scored 9 with no calques"),
 ("I-8", "ENDPOINTS, NOT READING",                 "our own read gate verifies endpoints"),
]
print("\n=== A1. CLAIM VERIFICATION — every claim against the row it cites ===")
bad = 0
for fid, frag, claim in CLAIMS:
    if fid not in rows:
        print(f"  [FAIL] {fid} is not a register row  ({claim})"); FAIL.append(fid); bad += 1; continue
    if frag not in rows[fid]["text"]:
        print(f"  [FAIL] {fid} does not contain {frag!r}  ({claim})")
        FAIL.append(f"{fid}:{frag}"); bad += 1
print(f"  {len(CLAIMS)} claims checked, {bad} failed, "
      f"{len({c[0] for c in CLAIMS})} distinct rows cited")

# -------------------------------------------- consequence groups (the deliverable's spine)
# Exactly one group per skill finding.  Groups are by CONSEQUENCE, deliberately
# cutting across the register's root-cause clusters.
GROUPS = {
 # C31 D7 E17 E18 F49 F50 G15 G16 ADDED 2026-12-14, filed from phase 3's first Cowork run (D01, UK): D7, a
 # value pushed one tab stop right with every count equal, looks wrong on the page; C31 (the cap blind to a
 # rewrite), G15 (check 3 failing a doubling the source carries) and G16 (report lines stating what did not
 # happen) are checks saying something about the run that is not so; E17 E18 F49 F50 are shipped
 # instructions or lexicon rows that are wrong or silent, E16's and F46's group.
 # B10 ADDED 2026-09-24 (branch 11 slice 1, found by its delivered-document check). strip_noop
 # removes a tracked-change wrapper WHOLE because its text is a no-op, and the comment anchors
 # inside go with it -- three comments shipped unreachable on D08, which is A2's harm, so it
 # sits in A2's group and beside B3, the same pass's other defect.
 # A24 AND A25 ADDED 2026-09-28 (branch 11 slice 3a, proved with the real scripts on synthetic
 # input): a header or footer's deleted text is never offered for translation and ships in the
 # source's words, and a comment's deleted text is emptied. C19's glossary is here for shipping
 # source-language text, and A24 is that in the reject reading; A25 is the text itself gone.
 # F48 ADDED 2026-10-12 (branch 12 slice 12b, filed and closed): one Italian numbering format string, in
 # numbering the document uses, shipped untranslated -- source-language text in the delivery, S3's and
 # E4's shape on a covered language, so it sits beside them.
 "1 loses content": """
   A1 A2 A3 A6 A8 A9 A16 A19 N1 C19 C17 C23 C28 C12 M1 B3 B8 A15 J1 C16 C13 C14 F16 F27 E4 S3 C2
   B10 A24 A25 F48 B11 A27 A29
   """,
 # A20 added 2026-09-02 (branch 6, fourth slice). Apply slices the STRIPPED `en` with offsets
 # authored against the UNSTRIPPED one, so leading whitespace shifts every declared span and
 # the emphasis lands on the wrong words -- every character present, which is why it belongs
 # here and not in group 1. Found BY the F16 guard firing on correct input.
 # A21 AND A22 added 2026-09-08 (branch 7), both for the same reason: every character is
 # present and the PAGE is wrong.
 #   A21  a ruby annotation is destroyed and its READING SURVIVES, glued to its base in the
 #        paragraph's text -- so nothing is lost and the page reads `yomikanji` as flat
 #        characters where a reading should sit above a base.
 #   A22  a w:fldSimple's cached result is consumed into the English AND still rendered by
 #        the field, so the clause number prints TWICE.
 # AND A22's GROUP DELIBERATELY DIVERGES FROM A9's, WHICH IS THE SAME DEFECT IN THE OTHER
 # FIELD FORM AND SITS IN GROUP 1. Duplication is not loss, so group 2 is the honest
 # consequence; A9's placement is arguable and is not this branch's to move. The divergence
 # is recorded rather than resolved by quietly following the older row -- if A9 is ever
 # re-grouped, these two should move together.
 # A23 ADDED 2026-09-28 (branch 11 slice 3a): a multi-paragraph comment arrives as one paragraph --
 # every character there, the breaks gone, so the page is wrong and nothing is lost.
 # R2 ADDED 2026-10-20 (step 13): R1's residue, the language tags 13.2 left in the parts it did not touch --
 # R1's page-level consequence, on the text those tags cover.
 "2 looks wrong on the page": """
   A4 A5 A7 A10 A11 A12 A13 A14 A17 A18 A20 A21 A22 O1 D1 D2 D3 D4 D5 D6 B1 B7 F7 F13 F19
   F22 C20 E9 E12 R1 A23 R2
   D7 A26 A28 J3 A30 A31 A32 A33 A34
   """,
 # G10 added 2026-08-12 (branch 5). THIS LIST IS THE SOURCE and §9.1's table is generated
 # from it — a hand-edit to the document alone leaves the two disagreeing, which is exactly
 # how this tool caught the omission.
 # G12 added 2026-08-21 (branch 14): the residue the quality_check slice leaves behind,
 # measured and deliberately UNCLASSIFIED because classifying it needs the finding text read
 # and each finding embeds real instrument text. It belongs in group 3 for the same reason
 # every other G row does — the check says something about the document that may not be so.
 # G13 ADDED 2026-09-25 (branch 11 slice 2b's exploration): quality_check fails Step 9 on six
 # renderings the lexicons prescribe -- a finding about the document that is not so, G12's group.
 # W5 ADDED 2026-09-28 (4): the delivery step renamed a Word file into place, and a security agent that
 # ends any process doing so ends the run while it can still look finished -- a run that says it worked.
# C30 ADDED 2026-09-29 (3) (branch 11 slice 4b): no gate refused a scaffold placeholder left in `en` or
# a segment, so one would have printed as literal text past every check reporting clean.
# G14 ADDED 2026-10-30 (sub-step 14.4): lexicon_compliance's 'Article N' warning was silent on an internal
# reference written 'of the' -- a check whose silence said the document was right when it was not.
 "3 says it worked when it did not": """
   C1 C3 C4 C5 C6 C7 C8 C9 C10 C11 C15 C18 C21 C22 C24 C25 C26 C27 G1 G2 G3 G4 G5 G6 G7 G8 G9
   G10 G11 G12 G13 S1 S2 H1 H2 H4 L1 L4 L6 W3 W4 X1 X2 X4 X6 W5 C30
   G14
   C31 G15 G16 C32 C33 G17 G18 C34 G19
   """,
 # E15 ADDED 2026-10-09 (fix/lexicon-table-widths): two shipped sub-lexicons carried table rows wider
 # or narrower than their header, and nothing read the shipped trees' tables -- the dictionary data's
 # shape differing from what its readers assume, E13's group.
 # Z1 Z2 Z3 ADDED 2026-12-09 (sub-step 22.1, build plan section 3.22): lawve.ai's word-matching security audit
 # reads a lexicon row, a Polish headword and the seam's zero-width space as hazards. Nothing read the shipped
 # trees the way that checker does -- E15's shape, a property of the package's data nothing kept in check.
 "4 hard to keep correct": """
   U1 V1 V2 W1 W2 T1 T2 T3 T4 T5 T6 F21 F23 F32 F36 F37 F38 L2 L3 E1 E2 E3 E5 E6 E10 E11 E13 E14 Q1 Y1
   E15 Z1 Z2 Z3 Y5
   """,
 # C29 added 2026-09-02 (branch 6, fourth slice). A gate crashes printing its own finding and
 # apply announces the crash as "INTENTIONAL BLOCK ... the script is working as intended",
 # sending the operator to read a message that was never printed. It is here rather than in
 # group 3 because nothing claims to have WORKED -- what is wrong is the shipped account of
 # what happened, which is F35's collision arriving from a third direction.
 # F43 AND F44 ADDED 2026-09-10, and F43 had been UNASSIGNED SINCE IT WAS FILED ON 2026-09-09 --
 # this file exited 1 on "1 unassigned" for a day and the handoff recorded that as a standing
 # red rather than as a row nobody had placed. They are one pair: F43 asked whether unfilled
 # header/footer scaffolds meant source-language text shipped (measured: NO, and the document
 # carrying five of the seven has ENGLISH as its source language), and F44 is what the
 # investigation found instead -- `--extract` tells the operator an already-English header may
 # be left null and `--apply` then REFUSES the result, on 3 of 9 real documents, having never
 # once fired on a real defect. Both are the shipped account being wrong rather than the code,
 # which is this group, and F43 belongs here rather than in group 1 precisely because nothing
 # was lost: what misled was the manual, and then a fill rate read as if it were a defect rate.
 # B9, F45 AND F46 ADDED 2026-09-23 (branch 10 slice 3b), all three for the reason B5, B6
 # and F29 sit here: a shipped table or map contradicts a shipped lexicon, and the operator
 # who follows the lexicon is overruled. B9 is that pincer's wider population -- a term the
 # reference calls correct, and three lexicon-listed names corrupted by a rewrite; F45 is
 # F29's free choice overridden by a SECOND script; F46 is the lexicons contradicting
 # THEMSELVES, a sub-lexicon offering what its own reference lists under Avoid.
 # F47 ADDED 2026-09-28 (branch 11 slice 3a): the comment script's --list tells the operator to copy
 # an already-English comment verbatim and shows it ESCAPED, so obeying it escapes the copy twice --
 # the shipped instruction is what is wrong, F15's shape.
 # J2 ADDED 2026-09-30 (session 2026-09-29 (5)'s page read, filed the next session): in the redline view a
 # deletion and the insertion beside it touch once the scrub removes the U+200B between them -- and at 18 of
 # 18 such seams the SOURCE's redline touches there too, so no delivery differs from its source. What is
 # wrong is the reason Step 4's Rule 1 gives for the device, which is this group's shape, F15's and F47's.
 "5 the manual is wrong": """
   F1 F2 F3 F4 F5 F6 F8 F9 F10 F11 F12 F14 F15 F17 F18 F20 F28 F29 F30 F31 F33 F34 F35 F39 F40
   E7 E8 K1 K2 K3 H3 L5 B2 B4 B5 B6 X3 X5 Y2 Y3 Y4 F41 F42 C29 F43 F44 B9 F45 F46 F47 J2
   E16
   E17 E18 F49 F50 F51 F52 F53 F54 F55 F56 F57 F58 E19 E20 F59
   """,
}
# -------------------------------------------- options (a row may need more than one)
OPTIONS = {
 # A6 LEFT THIS OPTION ON 2026-09-02 and A3 gained a SECOND owner below. Branch 6's two
 # slices closed A1 A2 A8 A9 F27 and placed 25 of D06's 26 table-of-contents entries, which
 # closes A3's TOC and doubled-tab instances. It reaches NEITHER A6's glued bullets (a
 # different paragraph shape, no boundary that translates to itself) NOR A3's remainder --
 # D02's tables, D05's hanging indent, D11's mid-phrase tabs -- whose positions cannot be
 # recovered from one unbroken English string. Those are option 3's per-run English.
 # A21 AND A22 ADDED 2026-09-08 (branch 7, the container inventory), and NEITHER IS BRANCH
 # 7's to fix. Both came out of the 20-shape sweep that measured the container class properly
 # for the first time, and both are PINNED in tests/test_container_inventory.py -- the
 # current outcome asserted, so a later branch has to change it deliberately rather than
 # silently.
 #   A21  a w:ruby annotation is DESTROYED, ruby/rubyBase/rt 1->0. Putting it back needs
 #        per-run English, which is option 3's, so it is here for its CAUSE and there for
 #        its fix -- the same double assignment A3 carries.
 #   A22  a w:fldSimple whose cached result is consumed prints the number TWICE. It is A9's
 #        defect in the one field form clause 3 cannot see, so it belongs to this option
 #        beside A9.
 "1 preserve-by-default in apply": """
   A1 A2 A3 A8 A9 A16 A19 N1 A21 A22 C16 C17 C19 F16 F27 D4 T1 T6
   """,
 # G10 added 2026-08-12 (branch 5) — see the note on group 3 above.
 # B10 added 2026-09-24 beside B8, for B8's reason: this option's delivered-document check is
 # what saw it, and its fix is option 6's.
 # A23 A24 A25 AND F47 ADDED 2026-09-28: branch 11 slice 3a's side-part arm is what sees all four.
 # A23's fix is this option's too -- slice 4's fifth one-script fix, Wouter's, 2026-09-25 (4). The
 # other three have NO decided fix, so they are placed here and nowhere else: option 1's
 # preserve-by-default is the obvious home for A24 and A25, and assigning it would be a decision
 # nobody has taken.
# F48 ADDED 2026-10-12 beside S3 and E4: the numbering translator's dictionary miss, now listed and, on a
# declared language, stopped -- this option's 'say what was left' principle.
# G14 ADDED 2026-10-30: filed and closed by sub-step 14.4 beside G2 and G8, the same rule's scoping.
# C30 ADDED 2026-09-29 (3): filed and closed by branch 11 slice 4b beside C4, C13 and C14, the
# notes-side gates this option's branch 11 carried.
 "2 check against the original": """
   C1 C2 C3 C4 C5 C6 C7 C8 C9 C10 C11 C12 C13 C14 C15 C18 C20 C21 C22 C23 C24 C25 C26 C27 C28
   G1 G2 G3 G4 G5 G6 G7 G8 G9 G10 G11 G12 G13 S1 S2 S3 H1 H2 H4 L1 L4 L6 E4 J1 M1 B8 D2 D5 U1 V1
   B10 A23 A24 A25 F47 C30
   F48
   G14
   """,
 # A3 AND A6 BOTH ARRIVED HERE 2026-09-02. A3 is deliberately in TWO options -- the header
 # above says a row may need more than one, and A3 genuinely does: option 1 closed the
 # instances whose tab position is provable from the source, option 3's per-run English is
 # what makes the rest knowable. A6 is here alone.
 # A20 added 2026-09-02 (branch 6, fourth slice). It is the `en_runs` trust problem from a
 # third side -- C20 is a span the operator forgot to declare, C13 a range nothing checks, and
 # A20 offsets that index a DIFFERENT STRING from the one apply slices. The fix is a decision
 # about which string is authoritative, which is what this option is for.
 # A21 added 2026-09-08 (branch 7) alongside its option-1 entry, for the same reason A3 sits
 # in both: option 1 is where the destruction happens, and option 3's per-run English is the
 # only thing that could put a ruby annotation back. A single unbroken `en` string carries no
 # boundary saying which characters were the reading and which the base.
 "3 say what the formatting is": """
   A3 A4 A5 A6 A7 A10 A11 A12 A13 A14 A17 A18 A20 A21 O1 C13 C20 D6 F7 F13 F19 F22 L2 L3
   """,
 # E16 ADDED 2026-10-09 (fix/lexicon-table-widths): a lexicon row named GENCON a time charter and
 # BALTIME an institution -- what a lexicon row SAYS, which is this option's lexicon family, E7's
 # and E8's, beside the rows whose content had to be written.
 "4 a home for document furniture": """
   E1 E2 E3 E5 E6 E7 E8 E9 E10 E11 E12 E13 E14 F17 F31 F33
   E16
   """,
 # C29 added 2026-09-02: half its fix is F36's exit-code class applied to the CALLER --
 # `_run_validator` maps every non-zero exit onto "intentional block", so a crash and a gate
 # are indistinguishable to it. That is this option's business; the packaging half is 8's.
 # F45 AND F46 ADDED 2026-09-23 (branch 10 slice 3b). F45 is here beside F29, and for F29's
 # reason: two authorities over one convention -- the lexicon's free choice and a script's
 # mandatory map -- which is this option's subject even though option 6's principle is what
 # closed it. F46 is here ALONE: which layer of the lexicon wins when a sub-lexicon offers
 # what its reference lists under Avoid is a decision about authority, not about a script.
 # R2 ADDED 2026-10-20 beside R1: built as step 13's sub-step 13.5, after 13.4 (Wouter, 2026-10-19 (2)).
 "5 one authority, one way out, more than one gear": """
   A15 C5 C7 C26 C29 E5 E10 F1 F2 F3 F4 F5 F6 F8 F9 F10 F11 F12 F14 F15 F18 F20 F21 F23 F28
   F29 F30 F31 F32 F33 F34 F35 F36 F37 F38 F41 H1 H2 H3 K1 K2 K3 L5 R1 D3 D5 F45 F46 R2
   """,
 # B9 AND F45 ADDED 2026-09-23: the passes' and the numbering map's authority to override a
 # lexicon-sanctioned rendering is exactly what slice 3b took away.
 # B10 ADDED 2026-09-24: strip_noop is post_process's auto-invoked pass and B10 is B3's pass seen
 # from the other side -- a wrapper removed on a condition it assumed and never tested, that
 # nothing but text lives inside it. Testing the assumed condition is this option's principle.
 "6 take post_process's authority away": """
   B1 B2 B3 B4 B5 B6 B7 B8 F29 D5 T1 T6 B9 F45 B10
   """,
 "7 one tree instead of two": """
   U1 V1 V2 C21 F34 F8 Q1
   """,
 # C29 added 2026-09-02: the other half of its fix is that a shipped script must write UTF-8
 # whatever the console code page is. That is a packaging property of the whole tree, not a
 # property of the one script that happened to print an arrow.
 # W5 ADDED 2026-09-28 (4): whether the package's delivery step survives the machine it runs on is a
 # property of the whole package, beside W1 to W4's install truncation.
 # E15 ADDED 2026-10-09 (fix/lexicon-table-widths): its guard, tests/test_shipped_tables.py, reads
 # every table of both shipped trees -- a property of the whole package, beside W2's sentinels.
 "8 protect the whole package": """
   W1 W2 W3 W4 C29 F35 Y1 Q1 W5
   E15
   """,
 # F43 and F44 added 2026-09-10. Both are a CLAIM being wrong rather than code: --extract
 # promises that leaving `en` null preserves an already-English header verbatim, --apply
 # refuses exactly that, and the two shipped sentences have to be reconciled before either
 # side is touched. Option 5 is NOT their home -- a compliant way out exists (write
 # `en == text` instead of null), so this is a contradiction to resolve, not a closed loop.
 # J2 ADDED 2026-09-30 beside J1: the fix it needs is to a stated reason, not to code. Branch 11's wiring
 # slice carries it (Wouter, 2026-09-30), so 9.3's branch-11 row names it as option 9's.
 "9 fix the claim, not only the code": """
   X1 X2 X3 X4 X5 X6 C5 C11 K1 J1 L6 F12 C10 F39 F40 F42 Y1 Y2 Y3 Y4 F43 F44 J2
   """,
 # Added 2026-08-05: pass B refuted option 3's claim to FIX the layout findings, so the
 # layout group needs an option of its own -- it is where decision 4 lives.
 "11 layout: see it and say so": """
   D1 D2 D3 D4 D5 D6
   """,
}

# Findings that NO option closes, declared rather than forced into one. A3 used the same
# convention for its seven non-structural rows. T2 technique bleed, T3 attention density,
# T4 state contamination, T5 five refuted batch predictions: all observations about how a
# multi-document session behaves. They are WHY T1 and T6 route to options 1 and 6, and no
# code change closes them.
EVIDENCE_ONLY = "T2 T3 T4 T5".split()
# Findings closed by a STEP that is none of the eleven options, declared for the same reason: step 22, the
# lawve.ai security flags (build plan section 3.22, Wouter's instruction of 2026-12-09), closes Z1 Z2 Z3, and
# forcing them into an option would be the false completeness the 2026-08-05 audit removed.
STEP_22_ONLY = "Z1 Z2 Z3".split()
# Findings filed in PHASE 3 (the full Cowork test), declared for the same reason: phase 2's options are
# closed, and these are repaired, if at all, by phase 3's step 3 (PLAN-3-cowork-test.md), which is no
# option. Filed 2026-12-14 from the first run; the second line from runs 2 to 6 the same day - A27 (comment
# anchors a wrapper took with it) and B11 (a fill-in blank deleted) losses, A26 and A28 (whitespace and a
# literal tab apply writes) on the page, C32 C33 G17 checks silent or wrong, F51-F55 shipped instructions. The
# last line, 2026-12-15, from runs 13 to 15 and a reverse-direction run: A29 (a comment range collapsed) a loss,
# A30 and A31 on the page, C34 a check fooled, E19 the UK lexicon's own default; E20 the US tree's *expiry*.
PHASE_3_ONLY = ("C31 D7 E17 E18 F49 F50 G15 G16 "
                "A26 A27 A28 B11 C32 C33 F51 F52 F53 F54 F55 G17 F56 F57 J3 G18 Y5 F58 "
                "A29 A30 A31 C34 E19 E20").split()
# Filed in PHASE 4 (PLAN-4-publish.md), which is no option either: F59, its step 1, the start check; A32 A33 G19,
# 2026-12-16, from run 19 - the first two repaired the same day, G19 for the first update.
# and A34, 2026-12-17, from phase 5 (PLAN-5-two-way.md), repaired there.
PHASE_4_ONLY = "F59 A32 A33 G19 A34".split()

def parse(m):
    out = {}
    for k, v in m.items():
        ids = v.split()
        for i in ids:
            out.setdefault(k, []).append(i)
    return out

def audit(name, mapping, exclusive):
    print(f"\n=== A2. {name} ===")
    seen = Counter()
    for k, ids in mapping.items():
        for i in ids:
            seen[i] += 1
            if i not in rows:
                print(f"  [FAIL] {k}: {i} is not a register row"); FAIL.append(f"{name}:{i}")
            elif i in POSITIVES or i in INSTR:
                print(f"  [FAIL] {k}: {i} is a positive/instrument row, not a finding")
                FAIL.append(f"{name}:{i}")
    for k in mapping:
        print(f"  {k:<52} {len(mapping[k]):>3}")
    print(f"  {'assignments':<52} {sum(len(v) for v in mapping.values()):>3}")
    if not exclusive:
        for i in EVIDENCE_ONLY + STEP_22_ONLY + PHASE_3_ONLY + PHASE_4_ONLY:
            seen.setdefault(i, 0)
    missing = [f for f in SKILL if f not in seen]
    tail = "" if exclusive else (f"  (of which {len(EVIDENCE_ONLY)} are EVIDENCE-ONLY, closed by no option: "
                                 f"{' '.join(EVIDENCE_ONLY)}; {len(STEP_22_ONLY)} closed by step 22, which is no "
                                 f"option: {' '.join(STEP_22_ONLY)}; {len(PHASE_3_ONLY)} filed in phase 3, "
                                 f"repaired by its step 3, which is no option: {' '.join(PHASE_3_ONLY)}; "
                                 f"{len(PHASE_4_ONLY)} in phase 4: {' '.join(PHASE_4_ONLY)})")
    print(f"  [{'FAIL' if missing else 'OK '}] every one of the {len(SKILL)} skill findings accounted for: "
          f"{len(missing)} missing{tail}")
    if missing:
        print(f"        {missing}"); FAIL.append(f"{name}: {len(missing)} unassigned")
    if exclusive:
        dupes = {i: n for i, n in seen.items() if n > 1}
        print(f"  [{'FAIL' if dupes else 'OK '}] exactly one group each: {len(dupes)} duplicated")
        if dupes:
            print(f"        {dupes}"); FAIL.append(f"{name}: {len(dupes)} duplicated")
    else:
        multi = {i: n for i, n in seen.items() if n > 1}
        print(f"  (informational) findings needing more than one option: {len(multi)}")
    return seen

G = parse(GROUPS); O = parse(OPTIONS)
gseen = audit("CONSEQUENCE GROUPS (must be exclusive and complete)", G, True)
oseen = audit("OPTIONS (complete; overlap allowed and expected)", O, False)

# severity per group / per option — the value column the row counts cannot give
def sevmix(ids):
    c = Counter(rows[i]["sev"].split(" ")[0] for i in ids if i in rows)
    return " ".join(f"{k}:{v}" for k, v in
                    sorted(c.items(), key=lambda kv: ["CRITICAL","HIGH","MED","LOW","POS"].index(kv[0])
                           if kv[0] in ["CRITICAL","HIGH","MED","LOW","POS"] else 9))

print("\n=== A3. SEVERITY MIX per consequence group and per option ===")
for k in GROUPS:
    print(f"  {k:<52} {sevmix(G[k])}")
print()
for k in OPTIONS:
    print(f"  {k:<52} {sevmix(O[k])}")

print("\n=== A3b. THE ARITHMETIC LINE UNDER §9.1 MUST MATCH THE TABLE ABOVE IT ===")
# THE TABLES IN §9.1 AND §9.2 ARE GENERATED FROM THIS FILE; THE SUM UNDER THEM IS TYPED.
# So every regeneration that adds a row leaves that sum behind, and nothing noticed: found
# 2026-08-21 reading `27 + 27 + 41 + 30 + 43 = 168` above a table already holding 43 in
# group 3 and 170 in total -- stale by two, in a line whose own severity-mix column
# disagreed with it as well. This asserts the typed line against the generated groups, per
# group and in total, so it cannot drift again.
# STEPB_PLAN_DOC: see the same lines in stepb_audit.py (register I-37).
import os as _os  # noqa: E402
_plan = Path(_os.environ.get("STEPB_PLAN_DOC") or ROOT / "PLAN-2-step-b.md")
if _os.environ.get("STEPB_PLAN_DOC"):
    print(f"NOTE: STEPB_PLAN_DOC is set - reading the plan from {_plan}", file=_sys.stderr)
_doc = _plan.read_text(encoding="utf-8")
_m = re.search(r"\*\*([\d]+(?:\s*\+\s*[\d]+)+)\s*=\s*(\d+)\s*.\*\*", _doc)
if not _m:
    FAIL.append("A3b: no `a + b + ... = n` arithmetic line found under §9.1 — it is the "
                "only human-maintained statement of these counts and must exist")
    print("  FAIL  the arithmetic line under §9.1 is missing")
else:
    _stated = [int(x) for x in re.split(r"\s*\+\s*", _m.group(1))]
    _stated_total = int(_m.group(2))
    _actual = [len(G[k]) for k in GROUPS]
    _bad = [(i + 1, s, a) for i, (s, a) in enumerate(zip(_stated, _actual)) if s != a]
    if len(_stated) != len(_actual):
        FAIL.append(f"A3b: the line lists {len(_stated)} groups, the table has "
                    f"{len(_actual)}")
        print(f"  FAIL  group-count mismatch: line {len(_stated)}, table {len(_actual)}")
    elif _bad or _stated_total != sum(_actual):
        for g, s, a in _bad:
            FAIL.append(f"A3b: §9.1's line says group {g} = {s}, the table has {a}")
            print(f"  FAIL  group {g}: line says {s}, table has {a}")
        if _stated_total != sum(_actual):
            FAIL.append(f"A3b: §9.1's line totals {_stated_total}, the table totals "
                        f"{sum(_actual)}")
            print(f"  FAIL  total: line says {_stated_total}, table has {sum(_actual)}")
    else:
        print(f"  OK    {' + '.join(map(str, _actual))} = {sum(_actual)}  — the typed line "
              f"matches the generated groups")

# THE COUNT IN THIS HEADING WAS TYPED ('the 11 CRITICAL findings') UNTIL 2026-09-24, when B10
# made it twelve -- a stated count beside the list that derives it goes stale on the next row.
crit = [f for f in SKILL if rows[f]["sev"].startswith("CRITICAL")]
print(f"\n=== A4. Which options carry the {len(crit)} CRITICAL findings ===")
for c in crit:
    owners = [k for k in OPTIONS if c in O[k]]
    print(f"  {c:<5} {rows[c]['sev']:<9} -> {owners}")

# ------------------------------------------------------------------- appendix
if "--appendix" in sys.argv:
    print("\n\n>>>>>>>>>>>>>>> TRACEABILITY APPENDIX (paste target) <<<<<<<<<<<<<<<\n")
    print("| # | consequence group | findings | severity mix |")
    print("|---|---|---|---|")
    for k in GROUPS:
        ids = sorted(G[k], key=lambda f: (re.match(r'[A-Z]+', f).group(), int(re.sub(r'\D', '', f))))
        n, _, rest = k.partition(" ")
        print(f"| {n} | {rest} | {' '.join(ids)} | {sevmix(ids)} |")
    print()
    print("| option | what it is | findings it closes or detects | severity mix |")
    print("|---|---|---|---|")
    for k in OPTIONS:
        ids = sorted(O[k], key=lambda f: (re.match(r'[A-Z]+', f).group(), int(re.sub(r'\D', '', f))))
        n, _, rest = k.partition(" ")
        print(f"| {n} | {rest} | {' '.join(ids)} | {sevmix(ids)} |")

print("\n" + "=" * 72)
print(f"FAILURES: {len(FAIL)}" + (f" -> {FAIL}" if FAIL else "  — PASS"))
sys.exit(1 if FAIL else 0)
