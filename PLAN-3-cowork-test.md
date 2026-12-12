# PLAN — Phase 3: the full Cowork test, and its repairs

| | |
| --- | --- |
| **status** | **NOT STARTED — PLANNED 2026-12-12, unattended, its questions ANSWERED on the recommended option and filed for Wouter's review** *(`temp/s1212-phase3-questions.md`; Wouter, 2026-12-12 at about 12:50: "You can also answer the questions yourself")*. Step 1 starts Monday 2026-12-14 |
| **purpose** | so that the skill that will be published has run, end to end, on every test document in the place its users run it — every failure seen, recorded and repaired before phase 4 publishes it |
| **serves** | section 3 of `CLAUDE.md`, phase 3 — **quality first** *(its section 2.2)*: phase 2's build proved on real documents, in the real host, before anything is published |
| **produces** | every test document run and recorded (outside the repository); step 20's graded run; one short document timed; each failure filed in the register and repaired, red first; INPUT POINT 2 held |
| **done when** | every test document has a recorded Cowork run; every failure found is repaired or carried to phase 4 by Wouter's word; the fixed subset, re-run on the repaired trees and graded with v3, has no criterion lower than its baseline; INPUT POINT 2 closed |
| **must NOT** | weaken an anti-drift safeguard, the 35-paragraph batch cap or a gate *(`CLAUDE.md` 2.4 item 5)*; change the grader (v3 until phase 3 ends); fix the skill in the middle of a run; reshape a tree or renumber the skill's steps (phase 4's); publish anything; put a real document's name, text or render into the repository |
| **depends on** | phase 2 closed; `PLAN-2-step-b.md` section 3.23 (this phase's intake), 3.20 (the graded run step 20 owes) and 4 (the test method); the skills `frozen-intermediate-test` and `input-point-2-review` |
| **size** | M (120) — four steps; the evidence goes to the register and the logs folder, never here |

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
| 3 | **The repairs, red first** (Mon–Sun) | so that what will be published carries no known fault | section 3.23's repairs, register C5 and F12 *(Wouter, 2026-12-07)*, and every failure steps 1 and 2 file | first `PLAN-3-opus5-migration.md` to `archive/` (its citations swept, the four confidentiality and table tools that name it given the `archive/` folder, the link count compared); then 3.23's items 2, 3, 4 and 6 (1, 5 and 7 confirmed on the same fixtures), C5's coverage check at skill Step 5, F12's report-before-acting mode, and each filed failure; the short-document gear designed from step 2's timing and put to Wouter | HEAVY | each repair red first on a synthetic fixture of the failure's SHAPE, green after, both trees, its own pull request with the trees' books re-recorded; every filed failure repaired or carried to phase 4 by Wouter's word | NOT STARTED |
| 4 | **Confirm, INPUT POINT 2, close** (Mon 12-21) | so that the repairs are proved on real documents and Wouter's own reading decides what is good enough to publish | the never-regress rule *(`CLAUDE.md` 5.3)* and INPUT POINT 2 *(5.4)* | every repair re-checked mechanically on frozen intermediates of phase 3's own runs (outside the repository); D01, D08 and D04 re-run in their original variant on the repaired trees and graded with v3; INPUT POINT 2 triaged per its skill; phase 3 closed | HEAVY | no criterion lower than the baselines; INPUT POINT 2 closed; the grader free to change after this | NOT STARTED |

## 3 — The current step: step 1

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

## 4 — What was learned that changes what is left

- **The grader installed in Wouter's account is v2** — byte-identical, 3 of 3 files, to the private backup of
  2026-07-30, not the frozen v3 (measured 2026-12-12 by fingerprint). Every phase-3 grade uses v3; the kit swaps it.
- **The translation skill in the account is an earlier UK package**, 198 files with no manifest; the kit replaces it.
- **Harness v2.2 refuses today's trees** — it expects the May version's 198 files and fingerprints. **v2.3** changes
  only those (199 files, the fingerprints of main's trees); what it records is unchanged, so its runs compare with
  July's. Built 2026-12-12 in the private folder, never committed.
