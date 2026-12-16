# PLAN — Phase 4: polish, then publish

| | |
| --- | --- |
| **status** | **IN PROGRESS since 2026-12-15** — started beside phase 3's last repairs on Wouter's word of that day; steps 1 and 2 done; **next: the two packages, then step 3, the confidentiality gate** |
| **purpose** | so that the skill people install is the one this project repaired, in both variants, checked once more for anything confidential, and refusing to start where it cannot work |
| **serves** | section 3 of `CLAUDE.md`, phase 4 — **quality first** *(its section 2.2)*: what was built and proved here reaches the people who use it, whole and safe to publish |
| **produces** | the start check in both trees; `tools/package.py` and `tools/publish.py`; two checked zips to share, UK and US; on Wouter's explicit OK, the two install repositories updated |
| **done when** | both install repositories hold the tree this repository holds at the published commit, proved by the manifest, and Wouter has said the release is out |
| **must NOT** | publish, push to another repository or make one public without Wouter's explicit OK *(`CLAUDE.md` 3.2)*; touch any `README.md` — they are his; soften a safeguard, the 35-paragraph batch cap or a gate *(2.4 item 5)*; renumber the skill's steps; **add a file to either tree: each holds 199, the most an install takes** *(Wouter, 2026-12-15: "Make sure that in phase 4 we don't go over the file limit")* |
| **depends on** | phase 3's repairs merged and its full run green before step 3; `PLAN-2-step-b.md` section 3.23, the intake; the skill `publish-skill-archives` |
| **size** | M (120) — four steps |

**SESSION PURPOSE 2026-12-15, the hop for steps 1 and 2 - WHAT:** the start check rebuilt as a test of what a session can do, then the two release tools - **HOW:** one branch and one pull request for the hop *(Wouter, 2026-12-15: one merge per hop)*, each part red first, both trees, in a side checkout - **PURPOSE:** the skill is ready to publish on Friday 2026-12-18, on Wouter's explicit OK.

> **REWRITTEN AT THE END OF EVERY SESSION THAT TOUCHES THIS PHASE. REPLACE, NEVER APPEND.** If the plan changes,
> renumber it. The charter's section 7 owns the handoff.

## 1 — The calendar

*(Wouter, 2026-12-15, about 13:00: "Yes, go".)*

| when | what |
| --- | --- |
| **Tue 12-15 – Wed 12-16** | phase 3's repairs, and beside them steps 1 and 2 here; **everything that changes `uk/` or `us/` merged by Wednesday evening** |
| **Thu 12-17, morning** | phase 3's one full run; new packages from `tools/package.py` |
| **Thu 12-17, afternoon** | Wouter's three confirming runs in Cowork (D01, D08, D04), graded as they come |
| **Fri 12-18** | last fixes; step 3, the confidentiality gate; step 4, publication on his explicit OK |

**A fault found on Thursday moves publication later; it is never published with it.**

## 2 — The steps

| # | step | purpose | deliverable | done when | status |
| --- | --- | --- | --- | --- | --- |
| 1 | **The start check asks what a session can do, not where it runs** | so that the skill works wherever it can work, a cloud session included, and says so loudly where it cannot | skill Step 1a tests three capabilities — a shell that runs the scripts, a working folder that persists, a way to hand over the `.docx`; Chat mode gone from `SKILL.md` and the step documents, its discipline kept whole for every session; `verify_diligence.py --mode workspace`, or `chat`, a FAIL; register F59; 22.1's known list re-baselined | `tests/test_start_check.py` red on main and green on both trees; the commands of Step 1a run as written on this host; a declared `chat` fails the audit; **what only a run in the Claude app can show is named, and looked at in Thursday's runs** | DONE 2026-12-16 — built 12-15; its Cowork half waits on Wouter's confirming runs |
| 2 | **The two archives, and the publish script** | so that a release is one command that cannot ship the wrong bytes, and a push that waits for Wouter's yes | `tools/package.py`, one zip a variant from the committed tree; `tools/publish.py`, a plain copy into local clones of the two install repositories that shows the difference and stops | the archive's file list and bytes equal the manifest's; the same commit gives the same archive; a dirty tree, a missing or stale manifest and a 200th file are each refused; `publish.py` pushes nothing without a flag that names the repository and the version, proved on scratch repositories; `tools/size_budget.py` fails a 200th file on every push, whether or not it has a ceiling | DONE 2026-12-16 — built 12-15; no real install repository contacted |
| 3 | **The confidentiality gate** | so that nothing is published that cannot be taken back | the three controls of `CLAUDE.md` 5.6 over the two archives' unpacked contents, over the difference each install repository would receive, and over this repository's commit history, each saying what it read | every control read every file it was given, its planted control fired, and every hit is settled — removed, or judged published wording by name | NOT STARTED |
| 4 | **Publication** — Wouter's OK, asked for and given that day | so that users get it | version 2.0 set in both manifests; the two zips made for Wouter to share; the advice to work in Cowork and not in Chat taken out of both install repositories' READMEs *(Wouter, 2026-12-15)*; both differences shown to him, then, on his explicit yes in chat that day, both repositories pushed for him; the listing site's upload, his, and its security page read; the archives kept with the earlier revisions | each install repository's tree equals `uk/` or `us/` at the published commit, by the manifest; a fresh install of each package passes its own install check | NOT STARTED |

## 3 — What is left for later, and by whose word

Wouter, 2026-12-15, with the same "Yes, go": **the renumbering of the skill's eleven steps**, and **the listing
site's conformity items** — `SKILL.md` under 500 lines, an `evals/` folder, a `LICENSE` in the trees, `--help` on the
last three scripts *(section 3.23 of `PLAN-2-step-b.md`)*. Neither is needed to publish; each needs the trees changed,
and the two with a new file need a slot the 199-file limit does not have.

## 4 — What step 1 can and cannot prove here

**Proved on this host:** the three tests of Step 1a, run as the step writes them; that they tell a session that keeps
files from one that does not, on a folder deleted between the write and the read; that the audit fails a declared
`chat` and questions an undeclared one; that no other sentence of either tree still sends an operator to look for a
mode. **Only a run in the Claude app can show:** (a) that a cloud session with no computer folder attached finishes a
translation and hands the file over, and (b) that an operator without a shell, or whose folder does not persist,
obeys the stop. Thursday's three runs show (a) if one of them is started that way; (b) takes one short extra try in a
session with code execution turned off.
