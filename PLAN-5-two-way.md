# PLAN — Phase 5: the other direction, from English

| | |
| --- | --- |
| **status** | **DONE 2026-12-18**, all four steps; approved by Wouter and begun 2026-12-17; version 2.1 for internal use, #278 to #281; **this file moves to `archive/` next** |
| **purpose** | so that the same skill also turns a contract written in English into Dutch, Italian or one of the other nine languages, with the Word file as whole as in the first direction |
| **serves** | section 3 of `CLAUDE.md`, phase 5 *(Wouter, 2026-12-15 and 2026-12-17)* — **quality first** *(its section 2.2)* |
| **produces** | one skill that works both ways, UK and US; for internal use first, published later together with phase 4's step 4 *(Wouter, 2026-12-17: "publish it maybe in January with the two-way translation function")* |
| **done when** | a contract written in English comes out in each of the eleven languages on invented documents with nothing lost; Wouter has read one real contract in Dutch and one in Italian and finds them good; everything INTO English is byte for byte what version 2.0 gives; the full run is green |
| **must NOT** | add a script, a skill step, a lexicon or a sub-lexicon — each tree holds 199 files, the most an install takes; change any result of the first direction; soften a gate, the batch cap or a safeguard; touch the grader; publish anything |
| **depends on** | version 2.0 as merged (`ffe5da3`), full run 190 of 190 |
| **size** | M (120) — four steps |

**SESSION PURPOSE 2026-12-17, step 1, branch `phase5-step1-target`** — WHAT: the switch at skill Step 1c and every script that writes or judges English. HOW: red first on invented texts, both trees, then one pull request. PURPOSE: that no script damages or misjudges a text that is not English, and nothing into English changes.

**SESSION PURPOSE 2026-12-17, step 2, branch `phase5-step2-instructions`** — WHAT: the instructions out of English, one invented contract into eleven languages, the kit for three runs. HOW: blocks of their own, added lines only, then one pull request. PURPOSE: the operator translates well from English too, and not one instruction for translating into English changes.

**SESSION PURPOSE 2026-12-18, conductor, step 3** — WHAT: Wouter's three runs, 20 (Dutch), 21 (Italian), 22 (D08 into UK English). HOW: his view first, then the structure check on 20 and 21 and a fresh-session v3 grade of 22 beside run 19. PURPOSE: proof that the new direction reads well to him and that into English is still as good as 2.0.

**SESSION PURPOSE 2026-12-18, step 4, branch `phase5-step4-f1`** — WHAT: register F1 in both directions, words one author inserted and another struck, then version 2.1. HOW: diagnosed and proved red first on invented texts, both trees, the comparison into English beside version 2.0, one pull request. PURPOSE: that run 20 (English into Dutch) can deliver, with everything else into English byte for byte as 2.0.

## 1 — What was measured before planning

**2026-12-17, on `ffe5da3`, the uk tree, nothing patched** (`temp/s1217_rev_probe.py`: eight paragraphs of a contract made up in English
— definitions, a tracked change, an article reference, an amount, a date — through skill Steps 1c to 10 into six languages): **6 of 6
delivered; Italian, German, Spanish and Polish came out untouched.** Four gaps:

1. **The tidy-up deletes a needed word:** Dutch "die die", French "nous nous" (`post_process.py`'s duplicate-word pass). The US spelling and
   the terminology passes also edit correct target text (measured 2026-12-15: French "organisation"; Italian, four places, 12-14).
2. **A sentence left in English is not noticed:** there is no list of English marker words, so every leftover check says NOT SUPPORTED.
3. **The delivered file says it is in English** (`repack_docx.py` knows en-GB and en-US only).
4. **Every instruction says "into English"**, the header, numbering and comment scripts write English, and the word lists are only read
   from the other language to English.

Also to look at: the token check cuts words at accented letters ("miesi" of "miesięcznie"), so it checks less in these languages.

## 2 — The steps

| # | step | purpose | deliverable | done when | status |
| --- | --- | --- | --- | --- | --- |
| 1 | **The switch, and the scripts** | so that no script damages or misjudges a text that is not English | skill Step 1c also records the language translated INTO, English unless said; the passes and checks written for English run only then; the leftover check finds English; the file gets the right language setting; headers, numbering and comments follow the target; the token check reads accented letters | red first on invented texts in Dutch, French, German, Italian, Spanish, Polish; with English as the target every output byte for byte as before; both trees | DONE 2026-12-17 — all six parts; `tests/test_into_target.py`, a text made up for it, with a header, a comment and a numbered heading, into all eleven; section 4 |
| 2 | **The instructions** | so that the operator translates well in this direction | `SKILL.md` and the step documents: when it starts ("translate this" on an English document with no language named: ask), how the lists are read from English (several words on the other side: choose by the domain and the note, then keep to it), each language's own form for dates, amounts, quotation marks, clause words and defined terms; the note stays in the user's language | a needle per instruction; no file grows past a reviewed ceiling; 199 files | DONE 2026-12-17 — added lines only in both trees, no existing line changed; `tests/test_into_contract.py`, one invented contract of two pages into all eleven; a dry run by the instructions; section 5 |
| 3 | **The tests** | so that it is proved before anyone relies on it | invented documents into all eleven languages, checked mechanically; then Wouter's two real English contracts in Cowork, one into Dutch, one into Italian, which he reads; Chinese and Japanese marked as not yet judged by a reader | nothing lost in the structure check; his view given on both | DONE 2026-12-18 — the mechanical half done with step 2, in all eleven; run 21 (Italian) graded 9.47, *"it looks really good"*; run 22 (D08 into UK English) 9.5, as good as 2.0, accepted; run 20 (Dutch) stopped at repack on F1; run 23, the same contract on 2.1 into Dutch, 9.3, *"looks good!"*. Runs 21 and 23 are the one real contract in Italian and the one in Dutch |
| 4 | **Repairs, the full run, version 2.1 for internal use** | so that colleagues get one sound version | each fault repaired red first; one full run; two zips | the full run green; the zips equal to the commit | DONE 2026-12-18 — F1 repaired both ways, section 6, and proved on run 23; the full run 196 of 196; version 2.1, with the licence, the new description and the README (#279 to #281), its two zips outside the repository, for internal use |

**Later, before publishing (January):** a way to grade this direction, a reader for the Chinese and the Japanese, and phase 4's
step 4 with Wouter's yes on the day.

## 3 — Decided by Wouter

- 2026-12-15: no new file; one skill; an English document with no target named: the skill asks. A document that is not English stays into
  English unless he says otherwise. Other pairs (Dutch into Italian): out of scope, not ruled out by the design.
- 2026-12-17 (question tool): all eleven languages switched on, Dutch and Italian tested by him; judged by his reading and mechanical
  checks, no grade yet; version 2.0 shared internally, not published.

## 4 — What step 1 built, and what step 2 must now say

**The rule behind every ruling:** a pass or check that reads an English word runs only into English and otherwise says NOT SUPPORTED,
never PASSED; one that reads marks, figures, counts, tracked changes or the notes runs into every language.

| script | into every language | into English only |
| --- | --- | --- |
| `post_process.py` | spacing *(no space put between Chinese or Japanese words)*; doubled marks; a doubled word, reported and never deleted; the no-op strip; the drift gate | definition verbs, terminology, UK and US spelling, Annex, Article to Clause, quotes, line breaks in definitions, italics, Schedule page starts |
| `quality_check.py` | spacing, doubled marks, text left in the source language, numbering, length; a doubled word and figures as reports | definition verbs, terminology, Financing, quotes, titles, word order, internal Articles, "that precedes", bold and italic, definition order, spelling, cut-off endings |
| validators | batch cap, placeholders, length *(Chinese and Japanese at a third)*, quoted phrases, tabs, `en_runs`, joined words, double spaces, every token; new: a paragraph left word for word as the English | article and preposition rules; the repeated word |
| `lexicon_compliance.py` | the read receipt, with the list of the language translated INTO | every rule: each is about English wording |
| `repack_docx.py`, apply, the audit | every check, the remnant block with the English marker list | nothing |
| headers, comments, numbering | the operator's text; what is left as the English is named, and numbering in use stops the run | every built-in phrase map |

**The English marker list, measured:** one hit over 31,229 source cells of the word lists, a cell with an English gloss; none over 865
paragraphs of ten recorded documents in eight languages. It finds 94 in 100 English paragraphs of twelve words or more, one in three
of five to eleven: a short line left in English is found only where it stands exactly as the source, at skill Step 4b.

**For step 2, the instructions:** (1) Step 1c: `--into <language>`, and to ASK when none is named; (2) `translate_comments.py --list`
takes `--notes <paragraphs.json>` so that its reminder names the language; (3) every definition marked `"role": "definition"`, since the
detector of the section reads the English text alone; (4) Step 7 sorts by the language's own alphabet, and leaves Chinese and Japanese in
the source's order; (5) Step 8a always needs `--custom`, "Article %1" included; (6) the wording is judged by no script, so a second
reading by the operator takes the place of the scans that do not run; (7) the ZWSP seam of a tracked change stays, in every language.

## 5 — What step 2 built, and what it found

The method and the table of eleven languages stand in skill Step 3's document; `SKILL.md` says when each direction applies; every
other step document carries only what would otherwise be wrong. The invented contract and the dry run found, and this step repaired:

| found | where | repaired |
| --- | --- | --- |
| definitions between „ ”, ” ” or 「 」 were not recognised, so German, Polish, Hungarian and Finnish were not sorted, and Japanese stopped | `reorder_definitions.py` | the other languages' opening marks, read out of English only |
| a Chinese or Japanese footer with a word after the last page number was refused | `translate_headers_footers.py` | that word gets a run of its own, out of English only |
| a file whose link ids are words did not open *(register A34)* | `repack_docx.py` | both directions: Wouter's one exception, *"yes"* |
| the first declaration said it had replaced English | `source_language_markers.py` | it says so only where there was one |

**Known, and left:** an English sentence without a marker word passes skill Step 10; skill Step 4b names it, and the instructions say
to act on that. No reader has judged the Chinese and the Japanese.

## 6 — What step 4 built

**F1, both ways** *(Wouter, 2026-12-18: "Translate it, both ways"; register F1 owns the measurement)*. Run 20 stopped because
Word writes a partial deletion inside an insertion as one insertion holding the kept words and the other author's deletion:
the struck words had no segment, so apply never wrote them. Extraction and apply now give them an `ins_then_del` segment of
their own, the check after the tidy-up no longer demands words the tidy-up removes, and the delivered check rejects them with
their insertion. `tests/test_nested_deletion.py`, two invented fixtures, one each way: 26 of 54 red on main, 58 of 58 green.

**Into English, byte for byte** (`temp/s1217_same.py`, against main `38d70be`): 151 jobs, 4,487 outputs; all 19 replayable
recorded runs and all 31 older fixtures under four declarations unchanged. The only 8 jobs that differ are the two new
fixtures, the shape Wouter allowed: the struck words get their segment and their translation, the check after the tidy-up
asks 51 tokens where it asked 54, and the file is delivered where main refused it. **Version 2.1** in both manifests.

**Not changed:** skill Step 4's sentence on `ins_then_del` still describes only an insertion holding nothing else; left word
for word, its order to fill every such segment being what the new one needs.
