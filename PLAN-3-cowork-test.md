# PLAN — Phase 3: the full Cowork test, and its repairs

| | |
| --- | --- |
| **status** | **IN PROGRESS since 2026-12-14** — planned 2026-12-12, its questions confirmed by Wouter on 2026-12-14 *(section 4)*; step 1 is his, in Cowork; step 3's repairs run beside it, five merged on 12-14 (3.1, 3.2, 3.4, 3.5, 3.7); **next: the day's one full run, then 3.11 (I-46) and 3.3 pushed, then 3.12, 3.6, 3.8** *(section 3)* |
| **purpose** | so that the skill that will be published has run, end to end, on every test document in the place its users run it — every failure seen, recorded and repaired before phase 4 publishes it |
| **serves** | section 3 of `CLAUDE.md`, phase 3 — **quality first** *(its section 2.2)*: phase 2's build proved on real documents, in the real host, before anything is published |
| **produces** | every test document run and recorded (outside the repository); step 20's graded run; one short document timed; each failure filed in the register and repaired, red first; INPUT POINT 2 held |
| **done when** | every test document has a recorded Cowork run; every failure found is repaired or carried to phase 4 by Wouter's word; the fixed subset, re-run on the repaired trees and graded with v3, has no criterion lower than its baseline; INPUT POINT 2 closed |
| **must NOT** | weaken an anti-drift safeguard, the 35-paragraph batch cap or a gate *(`CLAUDE.md` 2.4 item 5)*; change the grader (v3 until phase 3 ends); fix the skill in the middle of a run; reshape a tree or renumber the skill's steps (phase 4's); publish anything; put a real document's name, text or render into the repository |
| **depends on** | phase 2 closed; `PLAN-2-step-b.md` section 3.23 (this phase's intake), 3.20 (the graded run step 20 owes) and 4 (the test method); the skills `frozen-intermediate-test` and `input-point-2-review` |
| **size** | M (120) — four steps; the evidence goes to the register and the logs folder, never here |

**SESSION PURPOSE 2026-12-14, hop Sub-steps 3.1 onward, log and known repairs - what - how - purpose:** step 3's first sub-steps - today's rulings logged, step 3's sub-step table written, the superseded Opus 5 plan moved to `archive/`, then section 3.23's known repairs, C5 and F12 - each on its own branch and pull request, red first on a synthetic fixture, both trees, its books re-recorded - so that what will be published carries no known fault.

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

**Heavy local runs** *(a full run is about 66 minutes on a quiet machine)*: **only by day, at most one a day, one per
closing batch of repairs**; the LibreOffice warm gate first; never two of this project's suites at once (they share
the tree and fixtures), another project's run being no hold *(Wouter, 2026-12-02)*; a suite lost to the load is
re-run alone and the record composed *(Wouter, 2026-12-04)*. Each pull request is pushed on its fast check.

| document | its purpose | read how often | cap |
| --- | --- | --- | --- |
| `PLAN-3-cowork-test.md` *(this)* | the order, each step's gate | every session of phase 3 | M, 120 |
| `evidence/REGISTER-findings.md` | every failure found, with its proof — by class and language only | per finding | none (a register) |
| the logs folder *(outside the repository)* | each run's transcript, delivered file, timings, grade and Wouter's notes | per run | none, never committed |
| `temp/s1212-monday-kit.md` *(gitignored)* | Wouter's one-page testing checklist | at each run | one page |

## 2 — The steps

| # | step | purpose | serves | deliverable | class | done when | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **Install, the combination, and step 20's graded run** (Mon) | so that phase 2's last open acceptance — no grade lost by reconciling the trees — is met first, and the host is understood before the corpus runs | step 20's acceptance *(iii)*, Q18 of 2026-12-11; the 2026-12-02 ruling that the first documents also test the Chat-Cowork route | the current packages installed and the grader at v3; what the combination does, written down; the install check's verdict; D01, D08 and D04 each run in BOTH variants under harness v2.3 and graded with v3 | HEAVY | six runs delivered and graded; each original variant's 17 criteria against its frozen baseline, a drop filed; the other variant's grades kept as its new baseline; step 20's row closed | NOT STARTED |
| 2 | **Every other test document, once** (Tue–Wed) | so that every failure the corpus can reach is seen before publication | the phase's purpose: everything run in the real host and recorded | D02, D03, D05, D06, D07, D09, D10, D11 in their original variant, and section 3.23's Italian re-run, without harness or grader; D10 timed per skill step (step 13's runtime, Wouter 2026-10-19 (2)); Wouter's blind view of each; the Italian re-run's before and after counted per kind | HEAVY | every document has a recorded run and Wouter's view; each failure filed in the register the day it is reported; the timing in `evidence/EVIDENCE-a3-structure.md` section 3.4 | NOT STARTED |
| 3 | **The repairs, red first** (Mon–Sun) | so that what will be published carries no known fault | section 3.23's repairs, register C5 and F12 *(Wouter, 2026-12-07)*, and every failure steps 1 and 2 file | first `PLAN-3-opus5-migration.md` to `archive/` (its citations swept, the four confidentiality and table tools that name it given the `archive/` folder, the link count compared); then 3.23's items 2, 3, 4 and 6 (1, 5 and 7 confirmed on the same fixtures), C5's coverage check at skill Step 5, F12's report-before-acting mode, and each filed failure; the short-document gear designed from step 2's timing and put to Wouter | HEAVY | each repair red first on a synthetic fixture of the failure's SHAPE, green after, both trees, its own pull request with the trees' books re-recorded; every filed failure repaired or carried to phase 4 by Wouter's word | IN PROGRESS 2026-12-14 — section 3 |
| 4 | **Confirm, INPUT POINT 2, close** (Mon 12-21) | so that the repairs are proved on real documents and Wouter's own reading decides what is good enough to publish | the never-regress rule *(`CLAUDE.md` 5.3)* and INPUT POINT 2 *(5.4)* | every repair re-checked mechanically on frozen intermediates of phase 3's own runs (outside the repository); D01, D08 and D04 re-run in their original variant on the repaired trees and graded with v3; INPUT POINT 2 triaged per its skill; phase 3 closed | HEAVY | no criterion lower than the baselines; INPUT POINT 2 closed; the grader free to change after this | NOT STARTED |

## 3 — The current steps: step 1 (Wouter's, in Cowork) and step 3 (here)

**What it is for** — phase 2 closed with one acceptance outstanding: step 20 reconciled the UK and US trees, and only a
graded run on real documents can show no translation got worse. It also opens the phase in the real host — the
Chat-Cowork combination of 2026-12-01 — before anything depends on it.

**What it must NOT do** — grade with any grader but v3 (the account held v2: the kit swaps it); vary the harness, the
thinking level (`extra`) or batch-versus-single inside the comparison *(`CLAUDE.md` 5.5)*; read or summarise a grade
before Wouter has written his own view; fix anything mid-run; type a document's file name into a Claude Code session.

**Verify** — each run's delivered `.docx` opens; a grade report exists for every run; the original variant's 17
criteria compared one by one with section 11 of `evidence/EVIDENCE-a3-structure.md`, the table derived, never typed.

**Test** — a declared N/A: this step changes nothing in the repository; it only measures.

### Its sub-steps

| # | sub-step | purpose | serves | deliverable | done when | status |
| --- | --- | --- | --- | --- | --- | --- |
| 1.1 | the packages, the harness and the kit | so that Wouter installs exactly the trees on main | step 1's install | two packages built from main into gitignored `temp/s1212-kit/`, each tree equal to its manifest; the grader v3 and harness v2.3 beside them; the kit | built and checked before Monday | DONE 2026-12-12 |
| 1.2 | install, and what the combination does | so that the host is described before it is relied on | the 2026-12-02 ruling | Wouter's notes: where the skill loads, a shell and a lasting folder or not, what the Chat-mode warning does; the install check's line | recorded in the logs folder | NOT STARTED |
| 1.3 | the fixed subset, both variants | so that step 20's acceptance is measured | step 20's acceptance (iii) | the six runs, the first through the combination; each graded with v3 after Wouter's view | six delivered and graded | NOT STARTED |
| 1.4 | the results filed | so that a drop is a register row, not a memory | the never-regress rule | the comparison derived after Wouter's view; any failure filed; step 20's row and section 3.20 closed | the table derived from the reports | NOT STARTED |

### Step 3, beside it in this repository — the repairs, red first

**Must NOT** — copy the 2026-12-09 run's working-copy fixes (evidence, not code: `PLAN-2-step-b.md` 3.23); add a
keyword to `LEGISLATION_KW`; soften rule 5 or 5a; touch a real document. **Verify** — each sub-step's *done when*,
red on main first. **Test** — the covering suites, both trees; the fast check per push, one full run a day at most.

| # | sub-step | purpose | serves | deliverable | done when | status |
| --- | --- | --- | --- | --- | --- | --- |
| 3.1 | the day's rulings logged; this table; the Opus 5 plan archived | so that phase 3 runs on recorded rulings with one live PLAN-3 | Q9; the rulings in section 4 | `DECISIONS-LOG.md`, 2026-12-14; `archive/PLAN-3-opus5-migration.md`, its live citations and the document tools' lists repointed, `archive/PLAN-*.md` globbed | citations 25 before, 26 after (one added), 12 at `archive/`; the three confidentiality controls and `md_tables.py` read it there | DONE 2026-12-14, #246 |
| 3.2 | the glyph run's other properties (3.23 item 2, A5); items 1 and 7 confirmed | so that English after a symbol glyph takes an ordinary run's properties | A5's two residues | apply's template taken past a glyph-only run, both trees; a fixture of a glyph-led paragraph, checkbox frames alone and beside text, a 9-point declared span | red on main, green after; items 1 and 7 unchanged | DONE 2026-12-14, #247 — 3 of 12 red on main, 12 of 12 green, both trees |
| 3.3 | quality_check's italic twin (item 3, B1) | so that a source italic the notes do not strip no longer blocks skill Step 9 | B1's open half | `check_formatting` asking post_process's question | an undeclared quotation silent; a run the notes strip still fires | BUILT, NOT MERGED — red 4 of 1528 on main `67c8750`, green 1528; its evidence and pull request are the next hop's (Q1 of `temp/s1214-questions.md`, taken) |
| 3.4 | the legislation tail's other forms (item 4, G12) | so that `Article N GDPR` and `Articles N to M of the GDPR` read as legislation | G12's open forms | the shared tail widened, both scripts | both forms silent; the internal control fires | DONE 2026-12-14, #248 — 6 of 16 red, 16 of 16 green |
| 3.5 | the boundary space (item 6, F27; Q6); item 5 confirmed | so that a space the source paragraph had survives | F27's space half | the strip keeps a boundary space only where the source paragraph has one | source space kept, stray space stripped; item 5's tab unchanged | DONE 2026-12-14, #249 — 3 of 6 red, 6 of 6 green |
| 3.6 | C5: coverage at skill Step 5 (Q8) | so that Hard Rule 3 is true before the English goes in | C5 | the existing coverage check run at skill Step 5, stopping on a gap | an unvalidated batch stops at Step 5 | NOT STARTED — planned: 24 suites run apply through one helper; its own sub-step and full run (Q2 of `temp/s1214-questions.md`) |
| 3.7 | F12: report first (Q7) | so that inspecting a file can never flatten a redline | F12 | `clean_conversion_artifacts.py` changes the file only on an explicit flag | the default leaves the file byte-identical | DONE 2026-12-14, #251 — 3 of 11 red, 11 of 11 green |
| 3.8 | rule 5a's scope stated (Q5) | so that no run patches a script that writes the document | Q5 | one condition added to rule 5a, both `SKILL.md` files, nothing softened | the rest of rule 5 byte-identical | NOT STARTED |
| 3.9 | each failure steps 1 and 2 file | so that nothing found is published | the phase's purpose | one pull request each, as filed | repaired, or carried by Wouter's word | NOT STARTED |
| 3.10 | the short-document gear | so that a short document does not wait 25 minutes | step 13's runtime | a design from step 2's timing, put to Wouter | his answer | NOT STARTED |
| 3.11 | register I-46: the path probe's user-folder hole | so that a confidentiality control blocks a home path of the initial-full-stop-surname shape | charter 5.6; register I-46 (PR #250) | `tools/publication_check.py`'s suppressor narrowed; `tests/test_path_probe.py`, vectors built at run time | red on main, green after; every committed document still passes | BUILT AND COMMITTED, NOT PUSHED — `f946ae5` on branch `i46-path-probe`: 2 of 7 red, 7 of 7 green; its push waits on a full run |
| 3.12 | B3: keep tracked deletions (Wouter, about 16:45 and 17:15, section 4) | so that reject-all always restores the original | register B3 | the tidy-up stops removing punctuation-only and space-only tracked DELETIONS, other debris still tidied | red first on a synthetic fixture; reject-all restores the original | NOT STARTED |

## 4 — Wouter's rulings of 2026-12-14 (conductor, about 09:45 to 10:05, by the question tool)

- **Q1-Q12 of 2026-12-12 CONFIRMED as taken; Q17 of 2026-12-11 (7c) KEPT DEFERRED** with its trigger. To `DECISIONS-LOG.md`.
- **Run folders:** fifteen built in the logs folder's `phase3\runNN-<id>-<variant>\` by `temp/s1214_build_run_folders.py`,
  each with its source copied by test id (found by content; 12 of 12 sources used), `PROMPT.txt`, the harness for runs
  1-6 and the unzipped US skill for US runs. Wouter picks the folder in Cowork; the delivery lands there.
- **The structural checker:** build it ("Yes, build it") — source against delivery, numbers only (footnotes, comments,
  tracked changes, tables, bold, fonts, pages); private in `temp/`, never committed; results shown after his note.
- **Grading: "I would not like to grade myself."** Claude Code grades with the frozen v3, locally (pandoc is the grader's
  converter on this host), in a session of its own, after his verdict; reports to the run folder; only scores relayed. **"Grade all 15"**
  (about 10:20): every run is graded, which replaces Q12's subset-only answer; runs 1-6 still carry step 20's comparison.
- **Timing:** start and delivery from file times; run 7 (D10) prompts the skill to print the time at each step.
- **Harness v2.4** (about 10:50): run 1 was stopped by Cowork's safeguards (`reasoning_extraction`) on v2.3's requests to
  record the operator's reasoning and thinking time. Wouter chose "Harness 2.4, reasoning removed": built by
  `temp/s1214_harness_v24.py` into the kit, those requests and the narrative journal's demand removed, the automatic
  record and factual notes unchanged; installed in run folders 1-6. Charter 5.5's harness row to be updated by a hop.
- **B3 changes** (about 16:45, by the question tool): the independent re-count (`tc-recount-1214.md`) found NO tracked change
  lost in runs 1-10, D08's three dropped punctuation-only deletions being register B3's designed removal. Wouter chose
  **"Keep tracked deletions"**: the tidy-up stops removing punctuation-only tracked DELETIONS (other debris still tidied),
  so reject-all always restores the original. A step-3 repair, red first on a synthetic fixture. **Its scope includes
  SPACE-only tracked deletions** (conductor, from his stated aim, put to him at about 17:15): run 11's reject-all
  reading glues two words where a removed space-only deletion was the only space between them.
- **Blind rule waived for runs 8-10** (about 16:30): *"You can give the grades don't worry"* — his comments to come later
  in one go; grades shown before his view for those runs only.
- **His notes: free text in the chat, "like here in the box"** — never a file name, a party name or a quotation.

## 5 — What was learned that changes what is left

- **The grader installed in Wouter's account is v2** — byte-identical, 3 of 3 files, to the private backup of
  2026-07-30, not the frozen v3 (measured 2026-12-12 by fingerprint). Every phase-3 grade uses v3; the kit swaps it.
- **The translation skill in the account is an earlier UK package**, 198 files with no manifest; the kit replaces it.
- **Harness v2.2 refuses today's trees** — it expects the May version's 198 files and fingerprints. **v2.3** changes
  only those (199 files, the fingerprints of main's trees); what it records is unchanged, so its runs compare with
  July's. Built 2026-12-12 in the private folder, never committed.
