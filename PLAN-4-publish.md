# PLAN — Phase 4: polish, then publish

| | |
| --- | --- |
| **status** | **IN PROGRESS since 2026-12-15** — started beside phase 3's last repairs on Wouter's word of that day; steps 1 to 3 done, the note to the user shortened twice and version 2.0 set 12-16, its full run passed the same evening; **step 4 WAITS: postponed by Wouter 2026-12-17, to go out together with phase 5, perhaps in January; until then 2.0 is shared internally** |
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
| **Wed 12-16, done** | phase 3's full run, green; Wouter's three confirming runs (D01, D08, D04) and D08 again, viewed and graded; step 3 |
| **Wed 12-16, evening, done** | the one full run on the final content: 190 of 190 |
| **Thu 12-17** | the phone test passed; publication postponed *(Wouter, 11:40)*; phase 5 begun |

**A fault found now moves publication later; it is never published with it.**

## 2 — The steps

| # | step | purpose | deliverable | done when | status |
| --- | --- | --- | --- | --- | --- |
| 1 | **The start check asks what a session can do, not where it runs** | so that the skill works wherever it can work, a cloud session included, and says so loudly where it cannot | skill Step 1a tests three capabilities — a shell that runs the scripts, a working folder that persists, a way to hand over the `.docx`; Chat mode gone from `SKILL.md` and the step documents, its discipline kept whole for every session; `verify_diligence.py --mode workspace`, or `chat`, a FAIL; register F59; 22.1's known list re-baselined | `tests/test_start_check.py` red on main and green on both trees; the commands of Step 1a run as written on this host; a declared `chat` fails the audit; **what only a run in the Claude app can show is named, and looked at in Thursday's runs** | DONE 2026-12-16 — built 12-15; its three tests let all three confirming runs through; the one start line and a session with no computer folder are not seen yet (section 4) |
| 2 | **The two archives, and the publish script** | so that a release is one command that cannot ship the wrong bytes, and a push that waits for Wouter's yes | `tools/package.py`, one zip a variant from the committed tree; `tools/publish.py`, a plain copy into local clones of the two install repositories that shows the difference and stops | the archive's file list and bytes equal the manifest's; the same commit gives the same archive; a dirty tree, a missing or stale manifest and a 200th file are each refused; `publish.py` pushes nothing without a flag that names the repository and the version, proved on scratch repositories; `tools/size_budget.py` fails a 200th file on every push, whether or not it has a ceiling | DONE 2026-12-16 — built 12-15; no real install repository contacted |
| 3 | **The confidentiality gate** | so that nothing is published that cannot be taken back | the three controls of `CLAUDE.md` 5.6 over the two archives' unpacked contents, over the difference each install repository would receive, and over this repository's commit history, each saying what it read | every control read every file it was given, its planted control fired, and every hit is settled — removed, or judged published wording by name | DONE 2026-12-16 on `e5d11fd`, by the conductor: nothing has to come out. Read: 199 and 199 files of the two zips; 14,417 (UK) and 14,202 (US) lines each install page would gain; 3,631 file versions, 750 commit messages, 467 refs and 274 pull requests of the history; not readable, the 6 deliberately broken invented fixtures. Both private lists loaded (93 and 13 patterns), a planted needle fired for each. Every hit was public already, Wouter's own author line, or a code shape; the commit messages of 2026-09-09's ruling stay as ruled. **What the next merge changed, the note and registers A32 and A33, was read again by the three controls**; so is anything later |
| 4 | **Publication** — Wouter's OK, asked for and given that day | so that users get it | version 2.0 set in both manifests *(done 2026-12-16; it publishes nothing)*; the two zips made for Wouter to share; the advice to work in Cowork and not in Chat taken out of both install repositories' READMEs *(Wouter, 2026-12-15)*; both differences shown to him, then, on his explicit yes in chat that day, both repositories pushed for him; the listing site's upload, his, and its security page read; the archives kept with the earlier revisions | each install repository's tree equals `uk/` or `us/` at the published commit, by the manifest; a fresh install of each package passes its own install check | WAITS *(Wouter, 2026-12-17)*: "I only want to share it internally first, then publish it maybe in January with the two-way translation function". Asked again on that day, both pages named |

**Added beside the steps:**

| what | purpose | on whose word | status |
| --- | --- | --- | --- |
| **The note to the user**: a short plain note in the chat; the technical record kept in the working folder, sent to nobody | so that the user reads what a lawyer needs to know, and nothing technical | Wouter, 2026-12-16 | DONE 2026-12-16 — run 19 wrote it, too long and too legal for him; made shorter and for anyone the same evening, on his *"Yes, like this"*; the shorter one seen in the phone test of 12-17: short, plain, nothing about the run |
| **A wholly deleted paragraph gets its English** (registers A32, A33) | so that correct notes never stop a run | Wouter, 2026-12-16: *"Yes, repair first"* | DONE 2026-12-16 — red first, both trees |

## 3 — What is left for later, and by whose word

Wouter, 2026-12-15, with the same "Yes, go": **the renumbering of the skill's eleven steps**, and **the listing
site's conformity items** — `SKILL.md` under 500 lines, an `evals/` folder, a `LICENSE` in the trees, `--help` on the
last three scripts *(section 3.23 of `PLAN-2-step-b.md`)*. Neither is needed to publish; each needs the trees changed,
and the two with a new file need a slot the 199-file limit does not have.

Wouter, 2026-12-16, of run 18's three lower scores: *"Accept, improve later"*. **For the first update after publication**, both
trees' `spanish-general-legal.md`: REUNIDOS with "THE PARTIES" and INTERVIENEN with "CAPACITY" as first choice; and a Spanish
row for a bank account, in the US tree "bank account / checking account". And the terms of run 19's source that no list
holds, rendered word for word there (its criterion 2, accepted by him the same day). And register G19: no warning for a double space at a paragraph's end that the source has too.

Wouter, 2026-12-16, about 19:30, question tool: F1 to the **first update** too. **2026-12-18, about 11:25: F1 OFF the list** —
*"Translate it, both ways"*, repaired in phase 5's step 4 *(`DECISIONS-LOG.md`, 2026-12-18)*. The same day, two from run 22
ON it. So its list is: G19; a deleted paragraph with no English should stop the delivery; the Spanish rows above; the
Finnish road-law and index terms of run 19's source; the double space next to a tracked deletion, counted and not blocked;
a highlight wider by a few words, the day and month together. **Phase 5 is built first.**

Wouter, 2026-12-18, about 16:50: *"put the three on the first update's list"* — run 23's three MEDIUM points (an English
contract into Dutch, the 2.1 trial): bold and highlight lost on deleted fragments in a few schedule lines, seen only with
every change rejected; in one comment, numbered lines lost the tab after their number; out of English, two defined terms
kept close to the English wording, and one term's singular in a different word from its defined plural.

## 4 — What step 1 can and cannot prove here

**Proved on this host:** the three tests of Step 1a, run as the step writes them; that they tell a session that keeps
files from one that does not, on a folder deleted between the write and the read; that the audit fails a declared
`chat` and questions an undeclared one; that no other sentence of either tree still sends an operator to look for a
mode. **Only a run in the Claude app can show:** (a) that a cloud session with no computer folder attached finishes a
translation and hands the file over, and (b) that an operator without a shell, or whose folder does not persist,
obeys the stop. **(a) is shown, 2026-12-17: the Claude app on Wouter's phone, no computer folder, an invented Dutch page,
version 2.0** — the one start line seen, the Word file handed over, the note short and plain, the date conflict planted in
the page named in it, nothing about the run. (b) still takes a session with code execution turned off.
