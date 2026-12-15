# PLAN — Phase 3: the full Cowork test, and its repairs

| | |
| --- | --- |
| **status** | **IN PROGRESS since 2026-12-14** — planned 2026-12-12, its questions confirmed by Wouter on 2026-12-14; steps 1 and 2: all fifteen runs delivered, graded with v3 and viewed by him; step 3's repairs run here, five merged on 12-14 (3.1, 3.2, 3.4, 3.5, 3.7); 3.11 and 3.3 on 12-15; **next: 3.6, then down section 3's table in order** |
| **purpose** | so that the skill that will be published has run, end to end, on every test document in the place its users run it — every failure seen, recorded and repaired before phase 4 publishes it |
| **serves** | section 3 of `CLAUDE.md`, phase 3 — **quality first** *(its section 2.2)*: phase 2's build proved on real documents, in the real host, before anything is published |
| **produces** | every test document run and recorded (outside the repository); step 20's graded run; one short document timed; each failure filed in the register and repaired, red first; INPUT POINT 2 held |
| **done when** | every test document has a recorded Cowork run; every failure found is repaired or carried to phase 4 by Wouter's word; the fixed subset, re-run on the repaired trees and graded with v3, has no criterion lower than its baseline; INPUT POINT 2 closed |
| **must NOT** | weaken an anti-drift safeguard, the 35-paragraph batch cap or a gate *(`CLAUDE.md` 2.4 item 5)*; change the grader (v3 until phase 3 ends); fix the skill in the middle of a run; reshape a tree or renumber the skill's steps (phase 4's); publish anything; put a real document's name, text or render into the repository |
| **depends on** | phase 2 closed; `PLAN-2-step-b.md` section 3.23 (this phase's intake), 3.20 (the graded run step 20 owes) and 4 (the test method); the skills `frozen-intermediate-test` and `input-point-2-review` |
| **size** | M (120) — four steps; the evidence goes to the register and the logs folder, never here |

**SESSION PURPOSE 2026-12-15, the conductor and its hops - what - how - purpose:** step 3 carried on - I-46 and 3.3 merged, then B3, C5 and the failures the fifteen runs filed, HIGH first; beside it runs 13 to 15 and the run 9 comment filed in the register - each repair on its own branch and pull request, red first on a synthetic fixture, both trees, its books re-recorded - so that what will be published carries no known fault.

> **REWRITTEN AT THE END OF EVERY SESSION THAT TOUCHES THIS PHASE. REPLACE, NEVER APPEND.** If the plan changes,
> renumber it. The charter's section 7 owns the handoff.

## 1 — On entry to this phase: the calendar, and the documents

**THE CALENDAR** *(Wouter, 2026-12-12, about 12:50 to 13:00: the skill finished in about 7 days from Monday; testing
Monday to Wednesday, fixing the four days after; lean, but every test and every fix in it; never overnight; from
Monday the machine is shared with other projects' heavy runs)*:

| days | Wouter, in Cowork | Claude Code, here |
| --- | --- | --- |
| **Mon 12-14** | step 1: install; the first run through the Chat-Cowork combination; step 20's graded runs | step 3 begins: the known repairs |
| **Tue 12-15 – Wed 12-16** | step 2: every other test document, once; his blind review as each lands | each failure he reports filed in the register the same day; known repairs go on |
| **Thu 12-17 – Sun 12-20** | (free; answers questions) | step 3: every repair, red first, a pull request each |
| **Mon 12-21** | step 4: three confirming runs, graded | step 4: the mechanical re-check; phase 3 closed; **phase 4** — polish, packaging, publication on his explicit OK only — follows at once |

**Local runs** *(Wouter, 2026-12-11 about 12:20, confirmed 12-15)*: each sub-step runs only the suites that NAME the
files it changed, plus `parity_check` and the three confidentiality controls, and is pushed with the reasoned override;
**ONE full run, at the end of step 3**, by day, with time left to fix what it finds; a suite lost to the load is re-run
alone and the record composed *(12-04)*; another project's run is no hold *(12-02)*.

| document | its purpose | read how often | cap |
| --- | --- | --- | --- |
| `PLAN-3-cowork-test.md` *(this)* | the order, each step's gate | every session of phase 3 | M, 120 |
| `evidence/REGISTER-findings.md` | every failure found, with its proof — by class and language only | per finding | none (a register) |
| the logs folder *(outside the repository)* | each run's transcript, delivered file, timings, grade and Wouter's notes | per run | none, never committed |
| `temp/s1212-monday-kit.md` *(gitignored)* | Wouter's one-page testing checklist | at each run | one page |

## 2 — The steps

| # | step | purpose | serves | deliverable | class | done when | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **Install, the combination, and step 20's graded run** (Mon) | so that phase 2's last open acceptance — no grade lost by reconciling the trees — is met first, and the host is understood before the corpus runs | step 20's acceptance *(iii)*, Q18 of 2026-12-11; the 2026-12-02 ruling that the first documents also test the Chat-Cowork route | the current packages installed and the grader at v3; what the combination does, written down; the install check's verdict; D01, D08 and D04 each run in BOTH variants under harness v2.3 and graded with v3 | HEAVY | six runs delivered and graded; each original variant's 17 criteria against its frozen baseline, a drop filed; the other variant's grades kept as its new baseline; step 20's row closed | RUNS DONE 2026-12-14, graded and filed; step 20's comparison and row open (1.4) |
| 2 | **Every other test document, once** (Tue–Wed) | so that every failure the corpus can reach is seen before publication | the phase's purpose: everything run in the real host and recorded | D02, D03, D05, D06, D07, D09, D10, D11 in their original variant, and section 3.23's Italian re-run, without harness or grader; D10 timed per skill step; Wouter's blind view of each; the Italian re-run's before and after counted per kind | HEAVY | every document has a recorded run and Wouter's view; each failure filed in the register the day it is reported; the timing in `evidence/EVIDENCE-a3-structure.md` section 3.4 | RUNS DONE 2026-12-14, all fifteen viewed; the last findings batch being filed |
| 3 | **The repairs, red first** (Mon–Sun) | so that what will be published carries no known fault | section 3.23's repairs, register C5 and F12 *(Wouter, 2026-12-07)*, and every failure steps 1 and 2 file | first `PLAN-3-opus5-migration.md` to `archive/` (its citations swept, the four confidentiality and table tools that name it given the `archive/` folder, the link count compared); then 3.23's items 2, 3, 4 and 6 (1, 5 and 7 confirmed on the same fixtures), C5's coverage check at skill Step 5, F12's report-before-acting mode, and each filed failure | HEAVY | each repair red first on a synthetic fixture of the failure's SHAPE, green after, both trees, its own pull request with the trees' books re-recorded; every filed failure repaired or carried to phase 4 by Wouter's word | IN PROGRESS 2026-12-14 — section 3 |
| 4 | **Confirm, INPUT POINT 2, close** (Mon 12-21) | so that the repairs are proved on real documents and Wouter's own reading decides what is good enough to publish | the never-regress rule *(`CLAUDE.md` 5.3)* and INPUT POINT 2 *(5.4)* | every repair re-checked mechanically on frozen intermediates of phase 3's own runs (outside the repository); D01, D08 and D04 re-run in their original variant on the repaired trees and graded with v3; INPUT POINT 2 triaged per its skill; phase 3 closed | HEAVY | no criterion lower than the baselines; INPUT POINT 2 closed; the grader free to change after this | NOT STARTED |

## 3 — The current steps: step 1 (Wouter's, in Cowork) and step 3 (here)

**Step 1, his** — 1.1 packages, harness and kit (done 12-12); 1.2 install and what the Chat-Cowork combination does
(done 12-14: register F49, Y5); 1.3 the fixed subset in both variants (done 12-14); **1.4 open:** the original
variant's 17 criteria compared one by one with section 11 of `evidence/EVIDENCE-a3-structure.md`, the table derived,
never typed, then step 20's row and section 3.20 closed. **It must not** grade with any grader but v3, vary the
harness, the thinking level (`extra`) or batch-versus-single *(`CLAUDE.md` 5.5)*, or fix anything mid-run.

### Step 3, beside it in this repository — the repairs, red first

**Must NOT** — copy the 2026-12-09 run's working-copy fixes (evidence, not code: `PLAN-2-step-b.md` 3.23); add a
keyword to `LEGISLATION_KW`; soften rule 5 or 5a; touch a real document. **Verify** — each sub-step's *done when*,
red on main first. **Test** — the covering suites, both trees; the fast check per push, direct suites only; ONE full run when the last repair is merged.

| # | sub-step | purpose | serves | deliverable | done when | status |
| --- | --- | --- | --- | --- | --- | --- |
| 3.1 | the day's rulings logged; this table; the Opus 5 plan archived | so that phase 3 runs on recorded rulings with one live PLAN-3 | Q9; the rulings in section 4 | `DECISIONS-LOG.md`, 2026-12-14; `archive/PLAN-3-opus5-migration.md`, its live citations and the document tools' lists repointed, `archive/PLAN-*.md` globbed | citations 25 before, 26 after (one added), 12 at `archive/`; the three confidentiality controls and `md_tables.py` read it there | DONE 2026-12-14, #246 |
| 3.2 | the glyph run's other properties (3.23 item 2, A5); items 1 and 7 confirmed | so that English after a symbol glyph takes an ordinary run's properties | A5's two residues | apply's template taken past a glyph-only run, both trees; a fixture of a glyph-led paragraph, checkbox frames alone and beside text, a 9-point declared span | red on main, green after; items 1 and 7 unchanged | DONE 2026-12-14, #247 — 3 of 12 red on main, 12 of 12 green, both trees |
| 3.3 | quality_check's italic twin (item 3, B1) | so that a source italic the notes do not strip no longer blocks skill Step 9 | B1's open half | `check_formatting` asking post_process's question | an undeclared quotation silent; a run the notes strip still fires | DONE 2026-12-15 — red 4 of 1528 assertions on main `67c8750`, green 1528 |
| 3.4 | the legislation tail's other forms (item 4, G12) | so that `Article N GDPR` and `Articles N to M of the GDPR` read as legislation | G12's open forms | the shared tail widened, both scripts | both forms silent; the internal control fires | DONE 2026-12-14, #248 — 6 of 16 red, 16 of 16 green |
| 3.5 | the boundary space (item 6, F27; Q6); item 5 confirmed | so that a space the source paragraph had survives | F27's space half | the strip keeps a boundary space only where the source paragraph has one | source space kept, stray space stripped; item 5's tab unchanged | DONE 2026-12-14, #249 — 3 of 6 red, 6 of 6 green |
| 3.6 | B3: keep tracked deletions (Wouter, about 16:45 and 17:15, section 4) | so that reject-all always restores the original | register B3 | the tidy-up stops removing punctuation-only and space-only tracked DELETIONS, other debris still tidied | reject-all restores the original | DONE 2026-12-15 — 13 of 24 red, 24 of 24 green, both trees |
| 3.7 | F12: report first (Q7) | so that inspecting a file can never flatten a redline | F12 | `clean_conversion_artifacts.py` changes the file only on an explicit flag | the default leaves the file byte-identical | DONE 2026-12-14, #251 — 3 of 11 red, 11 of 11 green |
| 3.8 | C5: coverage at skill Step 5 (Q8) | so that Hard Rule 3 is true before the English goes in | C5 | the existing coverage check run at skill Step 5, stopping on a gap | an unvalidated batch stops at Step 5 | DONE 2026-12-15 — 5 of 8 red, 8 of 8 green, both trees |
| 3.9 | the source's own doubled mark (G15, HIGH) | so that a faithful document passes skill Steps 9 and 11a on the installed scripts | G15 | check 3 asks the source; `verify_diligence` forwards the original; skill Step 9's command names it | the source's doubling silent, an introduced one fires; an inherited list anomaly passes the audit | DONE 2026-12-15 — 5 of 12 red, 12 of 12 green, both trees |
| 3.10 | what apply does with a space-only change (A27, A26, both HIGH) | so that no anchor is lost and no view gains a space nobody declared | A27, A26 | a wrapper holding a non-text child is kept; the three space restorations ask whether a neighbour supplies the space; a check over the applied XML | space-only insertion holding a comment anchor survives; both views' spacing as declared | DONE 2026-12-15 — 16 of 27 red, 27 of 27 green, both trees |
| 3.11 | register I-46: the path probe's user-folder hole | so that a confidentiality control blocks a home path of the initial-full-stop-surname shape | charter 5.6; register I-46 (PR #250) | `tools/publication_check.py`'s suppressor narrowed; `tests/test_path_probe.py`, vectors built at run time | red on main, green after; every committed document still passes | DONE 2026-12-15 — 4 of 9 red, 9 of 9 green |
| 3.12 | edge spaces after the scrub (J3, HIGH) | so that Word glues no words at a tracked-change seam | J3 | `xml:space` set on every run the scrub leaves with an edge space; the delivered check counts the bare ones | zero bare edge-space runs in a seam fixture | NOT STARTED |
| 3.13 | a link in mid-sentence (A8, HIGH) | so that no link is dropped | A8 | a span naming the link's `source_run` is written inside the link; the delivered check counts links | the link kept on its words; an undeclared one named by the check | NOT STARTED |
| 3.14 | a comment on words in mid-paragraph, and a footnote mark's place (A29 HIGH, A1) | so that a comment still points at the words it questions | A29, A1 | the range marks and the reference put round the span that names their `source_run`; a collapsed range named by idx | the range holds its words where a span names the run; elsewhere the 2026-09-01 ruling stands | NOT STARTED |
| 3.15 | tabs at a paragraph's edge and on tracked paragraphs (F50 HIGH, A28) | so that obeying the tab rule never breaks the page | F50, A28 | extraction names each edge tab; skill Step 4 states the rule; the segment path writes a tab, never a literal character | tab count and place equal to the source's in each shape | NOT STARTED |
| 3.16 | the source's track-changes setting (F57, LOW; Wouter 12-15: *"Keep the source's setting"*) | so that a reviewer's next edit is recorded as in the source | F57 | repack keeps `w:trackRevisions` where the source has it, adds none where it has not; skill Step 10's doc follows | both cases on a fixture | NOT STARTED |
| 3.17 | rule 5a's scope stated (Q5) | so that no run patches a script that writes the document | Q5 | one condition added to rule 5a, both `SKILL.md` files, nothing softened | the rest of rule 5 byte-identical | NOT STARTED |
| 3.18 | post_process's duplicates pass, and the journal's word (B11, C33) | so that two blanks stay two and a pass's damage is seen | B11, C33 | the pass reads letters only; the delivered check trusts only an edit the source supports | two date blanks kept; a doubled word still reported | NOT STARTED |
| 3.19 | the completeness check: page-number footers, Step 8d's footnote file (G18, F54) | so that a footer with a page number passes | G18, F54 | the check reads fields as the capture writes them, and joins a part's fragments before comparing | a captured footer passes, an uncaptured one fires | NOT STARTED |
| 3.20 | the batch memory (C31, C32, C34) | so that the cap counts a rewrite and reads a deleted paragraph | C31, C32, C34 | the state keyed by file and index; a hash per validated `en`; a reset recorded; `deleted_text` ratio-checked | a rewrite counts against the cap | NOT STARTED |
| 3.21 | tabbed headers and footers (A31) | so that a footer's columns stay columns | A31 | the scaffold writes each tab; apply splits the English at its tabs | a three-column footer keeps its columns | NOT STARTED |
| 3.22 | the folded pair's formatting (A30) | so that a corrected word keeps its look | A30 | the collapsed run takes the inserted run's properties | highlight and size kept | DONE 2026-12-15, with 3.10 |
| 3.23 | two more legislation forms (G12, re-opened) | so that citing a regulation fails no audit | G12 | `Article 13(2)(b) of the GDPR` and `et seq.` read by the shared tail | both silent; the internal control fires | NOT STARTED |
| 3.24 | the look-at list: outgrown tab stops, keep-with-next chains (D7, D3; Wouter's notes on runs 13 and 9) | so that a shifted column is pointed at | D7, D3 | repack's look-at list names the paragraph | a wider label and a chain flagged, a fitting one not | NOT STARTED |
| 3.25 | the UK efforts standard (E19; Wouter 12-15: *"Yes, endeavours"*) | so that a UK reader meets the English standard | E19 | UK defaults to *endeavours*, *efforts* the marked alternative; US unchanged; a declared difference | every UK reference and sub-lexicon agrees | NOT STARTED |
| 3.26 | the instructions (F49 Y5 F52 F55 F56 MED; F51 F53 F58 E18 LOW) | so that no step tells an operator to do the wrong thing | those rows | the step docs and `SKILL.md`, both trees; no safeguard softened | each row's sentence corrected, a needle per row | NOT STARTED |
| 3.27 | noise and data (G16 G17 E17, LOW) | so that a report line says what happened | those rows | the lines, the preposition rule at seams only, the two lexicon rows agreed | each red first | NOT STARTED |
| 3.28 | the spacer that no longer works (D5; Wouter on runs 5 and 6) | so that no gap stands where the original had a page break | D5 | a repair only where it needs no guess about a source paragraph; else the choice put to Wouter | his note met, or his answer | NOT STARTED |

*(Open sub-steps renumbered into working order on 2026-12-15; old to new: `DECISIONS-LOG.md`, that date.)*

## 4 — Wouter's rulings of 2026-12-14, and his view of the runs

**Each ruling is in `DECISIONS-LOG.md`, 2026-12-14, (2) and (3)**; what still binds this phase:

- **Run folders** `phase3\runNN-<id>-<variant>\` in the logs folder hold each run's source, prompt, delivery and grade.
- **Every run is graded by Claude Code with the frozen v3, after his verdict**; only scores are relayed.
- **Harness v2.4** for runs 1-6 *(charter 5.5)*; the structural checker is private in `temp/`, never committed.
- **B3: keep tracked deletions**, punctuation-only and space-only — sub-step 3.6.
- **His views** (about 18:45 for runs 8 to 15): runs 8, 10, 11, 12, 14 and 15 no comments; run 9, a page break in the
  translation between pages 3 and 4 that the source has not (the grade measured the same); run 13, a nested list whose
  right-aligned amounts no longer line up as in the source (register D7's class, 3.24). *"Really great work - the skill
  works so much better. Only a few smaller things to fix it seems like."*
- **His notes: free text in the chat** — never a file name, a party name or a quotation; a page he shows is never stored
  or described beyond its class *(charter 5.6)*.

## 5 — What was learned that changes what is left

- **The grader in Wouter's account was v2 and the skill there an earlier UK package** (measured 2026-12-12 by
  fingerprint): every phase-3 grade uses v3, and the kit replaced both.
- **The harness pins a tree's file count and fingerprints**, so v2.2 refuses today's trees and each repair merged here
  moves them: step 4's runs need a harness re-pinned to the repaired trees.
