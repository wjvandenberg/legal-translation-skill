# A3 — Structural analysis

> **Phase 2, strand A3. The last strand of Step A.** Produces no code. This document is the input to
> **Step B**, alongside `REGISTER-findings.md`.
>
> **Date:** 2026-07-31. **Run at:** Opus 5, `max` thinking, in Claude Code.
> **Subject, fixed in advance by the charter:** the eleven structural observations in charter §4; the
> context-cost inventory; Wouter's hypothesis (observation 10) tested against graded evidence rather
> than reasoning; and — the one question A3 had to answer explicitly — **whether the extraction output
> format is the keystone.**
>
> **What A3 does NOT do.** It does not choose fixes and it does not draft the branch list. Choosing is
> Step B, with Wouter. A3 maps the ground and prices the options.

## How to read the evidence markers

Every factual claim below carries one of four markers, because the audit gate requires measured and
inferred to be distinguishable at a glance:

| marker | means |
|---|---|
| **[M]** | **Measured** in this session by a script over the rev44 trees, or read directly out of the cited file. Re-derivable; the scripts are in `temp/`. |
| **[C]** | **Cited** from `REGISTER-findings.md` or a changelog, and then checked against the file it cites. |
| **[I]** | **Inferred** — a reading of measured facts that could be wrong. Every keystone claim of the "this causes that" kind is marked here unless a controlled measurement isolates it. |
| **[P]** | **Prediction** — not observed on any document. Recorded so it is not mistaken for evidence. |

**Naming.** This document calls its six structural keystones **KS1–KS6**, deliberately *not* K1–K6,
because the register already has a cluster **K** whose findings are called K1 and K2. Wherever `K1`/`K2`
appear below without the `S`, they are the register's rows, not keystones.

**Two trees, two numbers.** Where UK and US differ, both are given. Charter §4's file-size block turns
out to describe the **US** tree **[M]** — see §5, observation 0.

---

## What the cluster letters mean — in plain English

*Added at Wouter's request, 2026-07-31. These letters have been used throughout the project and never
defined in ordinary language. A compact version now also sits in the register's own "How to read this".*

**A "cluster" is a group of findings that share one ROOT CAUSE** — not one symptom, not one document. The
whole point of the letters is that one structural fix may close several findings that look unrelated on
the page. The letter is a label for the cause; the number just distinguishes the findings within it.

**First, two pieces of vocabulary the letters keep depending on.** A **run** is a stretch of text inside a
Word paragraph that shares one set of formatting — change to bold halfway through a sentence and Word
splits it into two runs. **OOXML** is the XML format inside a `.docx`; a `.docx` is a zip file of XML
parts, and `word/document.xml` is the main one.

| letter | short name | what it actually means |
|---|---|---|
| **A** | run rebuild | When the skill puts the English back, it **rebuilds each paragraph's runs from scratch** and loses whatever the new runs cannot carry. **Two halves:** things *deleted* (footnote and comment markers, tab characters, hyperlinks) and formatting the skill has **no way to describe** (underline, highlight, small capitals, character styles). |
| **B** | `post_process` | A **mandatory clean-up script** that runs at the very end and **edits correct English into something else** — stripping italics the drafter chose, inserting page breaks the source never had, rewriting a statutory citation. |
| **C** | blind gates | The **automatic checks pass documents that are broken**, because of *what they compare*. The master case: the strictest check compares **sets of words**, so it cannot see order, punctuation, or a word deleted where the same word occurs elsewhere. |
| **D** | layout | **English is ~30% longer than the source**, and the devices that position text on a page — tab characters, padding spaces, runs of blank paragraphs — do not stretch with it. Preserving *how many* there are does not preserve *what they do*. |
| **E** | lexicon scoping | The dictionaries are organised **by legal domain × language**, so the right entry is often **not in a file the operator was told to read** — or, for document *furniture* like the "Signed at …, [date]" line, **does not exist anywhere**. |
| **F** | instruction contradictions | **Rules inside the skill that contradict each other, or are simply wrong**, so obeying one breaks another. The largest cluster. Three of them are *closed loops*: mandatory requirements that cannot be met at all. |
| **G** | false positives | **Checks that cry wolf.** Nine warnings, nine false, zero real findings on one document — which trains the operator to skim the one block that would show a genuine problem. |
| **H** | source == target | An **already-English document** fed to an English-output pipeline. Nothing in the skill notices, and three quality checks go inert while reporting PASS. |
| **J** | ZWSP leakage | A **zero-width space** — an invisible character the operator uses as a legitimate workaround — **survives into the delivered file**, where it can make a defined term unsearchable. |
| **K** | gate scope | **Nothing tells the operator that a check can be wrong about what it is checking**, and the skill's language actively discourages that conclusion. Cultural, not technical, and it is what makes every other scoping defect expensive. |
| **L** | definitions detection | The code that finds the **definitions clause guesses**, gets it wrong, and says nothing. Four documented misses, the fourth in a delivered client document. |
| **S** | language guessing | Scripts that need to know the **source language guess it, guess wrong, and still print CLEAN**. Four scripts, three different wrong answers, on one document. |
| **T** | batch behaviour | **What degrades when several documents run in one session.** The finding is that translation quality does *not* degrade — the *policing* of the pipeline does. |

**And the prefixes that are not clusters, because this is where the letters get genuinely confusing:**

| prefix | what it is |
|---|---|
| **P1–P26** | **Positives to preserve.** Things the skill does *right* that a fix must not break. |
| **I-1 … I-11** | **Measurement-instrument defects** — bugs in *our own* harness, grader and review tooling, not in the skill. Deliberately kept in a separate table so they can never contaminate a skill finding. *(They were called `H-n` until 2026-07-30, when they were renamed to stop colliding with cluster H.)* |
| **M1, N1, O1, Q1, R1, U1, V1, W1, W2** | **Single-instance findings** — one letter each, no cluster, because they share a root cause with nothing else. |
| **D01–D11, D03B** | **DOCUMENTS**, not findings. **This is the one real trap:** `D1`–`D6` are cluster-D *findings* and `D01`–`D11` are the eleven *corpus documents*. The register's own validator excludes the letter `D` from its cross-reference check for exactly this reason. **Two digits means a document; one digit means a finding.** |
| **CRITICAL / HIGH / MED / LOW / POS** | severity — CRITICAL means content lost or corrupted, HIGH means a visible defect. |

**Why there is no cluster I:** `I-n` was already taken by the instrument defects. **Why the letters jump
from D to E to F to G to H to J:** `I` is skipped for that reason and the rest were simply allocated in
the order the causes were discovered, not alphabetically — **the letters carry no ordering and no
priority.** `A` is first only because it was found first, though it does happen to be the largest.

---

## 0. Summary — the eleven conclusions

1. **The keystone question has a split answer, and the split is clean.** The extraction/apply data
   contract is the keystone for the **formatting** half of cluster A and for three F-cluster rows —
   but it is the cause of **none** of cluster A's content losses, which are where every CRITICAL row
   sits. Cluster A is two independent failures wearing one letter. **§1.**
2. **The register's own indicative branch 2, as scoped, would make A18 worse — measurably so.**
   "Carry a whitelist of incidental run properties from the matched source run" keeps the
   one-template-per-paragraph architecture, and A18 shows that a richer template *spreads* the deviant
   run's properties across the whole paragraph. **§1.3.** This is the sharpest single result of A3.
3. **Six structural keystones, not four.** The review's four are confirmed; A3 adds two — apply's
   structural contract, and `post_process`'s authority to overwrite faithful output. **§2.**
4. **One sequencing fact is not a preference: the gate substrate (KS3) is the instrument by which every
   other fix is judged.** CLAUDE.md's never-regress rule is unenforceable today, and KS1 and KS2 both
   change formatting in ways only a rendered/XML comparison can police. **§2.7.**
5. **Context is not a constraint under Opus 5, and the file-size work should be re-motivated.** The
   skill-side peak at Step 4 is **~64,500 tokens at the heaviest lexicon load A1 actually observed —
   6.4% of the 1M window** — and **~83,000 (8.3%)** on a profile heavier than anything A1 saw **[M]**. Charter observations 1 and 2 are
   correct as measurements and wrong as *context* arguments. **§3.**
6. **The install-truncation work has been measured against the wrong number for fourteen revisions.**
   The only cut position ever *observed* is **byte 55,466** (rev27, on `apply_translations_textmatch.py`).
   Every size check since rev30 has compared against **126,865**, recorded as "previously reported".
   **Three files in each tree are past the observed cut today**, including `SKILL.md` **[M]**. **§3.3.**
7. **Wouter's hypothesis is directionally right and currently false.** `SKILL.md` genuinely is
   variant-bearing; the scripts should not be, and today **they are — in executable logic, not
   comments**, with the **default (UK) tree carrying the degraded half** **[M]**. Convergence is not a
   mechanical merge: the two `references/general-legal.md` files carry **different substantive advice**,
   not mirrored advice. **§4.**
8. **A cross-cluster coupling nobody has recorded: cluster L's brittle detector silently disables the
   pipeline's only formatting gate.** `validate_en_runs.py` returns PASS whenever
   `find_definitions_section_in_texts` returns nothing, and cluster L documents four false negatives of
   that detector **[M]**. One detector, two consumers, both silent on failure. **§6; now register row L6.**
9. **The runtime complaint is right, and the cause is structural.** Re-derived from the twelve logs:
   **`minutes = 24.6 + 0.040 × paragraphs`** — about **25 minutes of fixed overhead and 2.4 seconds a
   paragraph**. The largest corpus document has **26× the paragraphs of the smallest and took 2.4× the
   time**. Translating is **43%** of the time; the pipeline around it is 57%, and on a 24-paragraph
   document **96%** of the run is fixed cost. **The skill has one gear. [M] §3.4.**
10. **The over-engineering is in capabilities, not in files.** No dead scripts, no orphan lexicons, and
   only 4% duplicated prose — but **four independent language detectors that gave three different wrong
   answers on one document, four remnant scanners, three bold/italic readers and two spelling tables that
   have drifted apart**. Every disagreement between copies is already logged as a defect. **There is no
   shared library — and the one capability with a single implementation is the one whose master defect is
   a one-place fix. [M] §3.5.**
11. **The register reorganisation is done and proved, the six new findings are written in, and the split
   is refused with reasons.** The move kept all 166 rows byte-identical and cleared the validator's
   standing warning; a second, unrecorded defect was found in the same pass — **eleven rows were not
   rendering as table rows at all**. The register now holds **172 rows / 135 skill findings**, validator
   **PASS, 0 failures, 0 warnings**, and a **deep audit of 94 independent re-derivations, 0 failures**.
   **§7, §8, §9.2.**

---

## 1. THE KEYSTONE QUESTION, ANSWERED

> *"Is the extraction output format the keystone? If `en_runs` is the binding constraint behind A12,
> A17, A18, C20 and half of cluster A, then Step B's indicative branch order is wrong and should open
> with extraction rather than the run-child whitelist."*

### 1.1 The answer

**For A12, A17, A18, C20 — yes, and more strongly than the question assumes.** They are not four rows
that happen to share a cause; they are four descriptions of one missing thing, and fixing extraction
also closes three instruction rows (F7, F13, F22) and removes 8 KB from the heaviest step doc.

**For "half of cluster A" — no.** The half it does not reach is the half that loses content, and that
is where every CRITICAL row sits.

**So the honest answer is that cluster A is two independent failures wearing one letter** **[M]**:

| | rows | what fails | where the fix lives | worst severity |
|---|---|---|---|---|
| **A-content** (7) | A1 A2 A3 A6 A8 A9 A16 (+N1, C19) | apply **deletes** structure it should keep, or never reaches it | `apply_translations_textmatch.py`'s child-classification loop; `repack_docx.py`'s part list | **CRITICAL** — a lost footnote, 14 unreachable comments, source-language text on page one |
| **A-format** (10) | A4 A5 A7 A10 A11 A12 A13 A14 A17 A18 (+C20, O1, E12b) | the pipeline **cannot represent** the formatting, so it cannot preserve it | `extract_paragraphs.py`'s output format and apply's rebuild | **HIGH** — appearance, plus one semantic case (A18's *spread*) |
| **A-exception** (1) | A15 | no compliant lever existed to repair another pass's damage | the exception channel, not the code | HIGH |

Fixing one closes none of the other's rows **[M]**. They are not sequenced; they are disjoint.

**One reclassification, made during the audit and worth flagging because it dates the mechanism.** A5 —
*"English prose landing in a `Symbol`-font run renders as Greek glyphs"*, from the June post-mortem — is
filed by the charter alongside A6's glued bullets as "re-concentration into one run". A6 is that; **A5 is
not.** English lands in a Symbol-font run because the rebuild copies `get_default_rpr_et()`'s template
onto every new run, and the template is the first run with an explicit `rPr`. **A5 is A18's mechanism with
`rFonts` as the property — the earliest recorded instance of it, two months before A18 was identified from
D02's highlight and D06's small capitals** **[I — reasoned from the code path; A5 is not reproducible from
the corpus and needs the synthetic fixture branch 2 already plans]**. Three properties, three documents,
one selection rule.

### 1.2 What `en_runs` actually is — measured at both ends

The register describes `en_runs` as carrying "bold/italic only". That is exact, and A3 can now state it
at the line, in both directions:

**At the producing end** — `extract_paragraphs.py` **[M]**:

- It emits, per source run: `start`, `end`, `text`, `bold`, `italic`, and *conditionally* `underline`,
  `font`, `sz`, `color`.
- It reads **no** `w:rStyle`, **no** `w:highlight`, **no** `w:smallCaps`, **no** `w:vertAlign`, **no**
  `w:shd`, **no** `w:strike` — verified by absence of the strings from the whole file **[M]**.
- It resolves **no style cascade**. `has_prop(rpr, 'b')` reads the run's own `rPr`; when that is absent
  it falls back to the **paragraph mark's** `rPr` — never the `pStyle` chain, never `docDefaults`.
- The doc says so itself, in the middle of rule 3 of `04-translate.md`: *"the extract reads run-level
  only and cannot distinguish 'silent' from 'explicitly false'"* **[M]**.

**At the consuming end** — `apply_translations_textmatch.py` **[M]**:

- The rebuild loop reads exactly four keys from an `en_runs` span: `start`, `end`, `bold`, `italic`.
  Nothing else is looked at, anywhere.
- On a tracked-change paragraph, `en_runs` is read for **one boolean** and nothing else — whether any
  span has `bold: true`, which sets `skip_bold_override`. *(This refines **A10**, which says `en_runs`
  is "computed, declared, validated and then ignored" on TC paragraphs: it is not wholly inert, it has
  exactly one effect, and that effect is to suppress a defect rather than to place formatting.)* **[M]**
- The rebuild takes its `rPr` template from `get_default_rpr_et()`, which — exactly as **A18** says —
  returns the first text-bearing run **that has an explicit `rPr`**, because the `if rpr is not None`
  test sits *inside* the loop. Its own docstring says "first text-bearing run" **[M]**.

**So the format is asymmetric.** The source-side description is richer than the instruction channel:
extraction *reports* underline, font, size and colour, and there is no way to ask for any of them back.
That asymmetry is why A12's list of "no vocabulary for" reads oddly against the code — the vocabulary
exists on the way in and dies on the way out.

**And the most damaging behaviour in cluster A is a deliberate compensation for that blindness, with a
code comment saying so.** `make_run_et()` always emits `<w:b w:val="0"/>` (and `bCs`, `i`, `iCs`) when
`bold=False`, and the comment reads **[M]**:

> *"We MUST emit the explicit off-override rather than simply omitting `<w:b>`, because paragraph styles
> can inherit bold from `basedOn` parents … If we omit `<w:b>` in that case, the style's inherited bold
> shows through and the entire body renders bold."*

That is the author choosing to **defeat the style cascade at apply time because extraction cannot
resolve it** **[I — the causal reading; the comment is measured, the "because" is my inference from the
absence of any cascade resolution upstream]**. It is what produced D06's `b=0` runs **0 → 694** and
`i=0` **1 → 680** (**A12** **[C]**). It is not a bug to be patched out; remove the off-flags without
computing effective formatting and D06's body renders entirely bold instead.

### 1.3 Why the register's indicative branch 2, as scoped, would make A18 worse

This is the load-bearing consequence and it changes Step B's shape.

`Roadmap → Phase 3 → branch 2` reads: *"carry a whitelist of incidental run properties from the matched
source run and merge with the `en_runs` bold/italic."*

**But there is no "matched source run".** Apply does not know which source run any English span came
from. It has one paragraph-level template, chosen by `get_default_rpr_et()`, and it deep-copies that
template onto **every** rebuilt run **[M]**. So "carry a whitelist of properties" can only mean "let
more of the template's properties survive the copy" — and A18 measured what that does **[C]**:

- D02: a six-run heading, only the **last** run highlighted, first five carrying no `rPr` at all. The
  template is therefore the highlighted run. Delivered: **one run, entirely highlighted** — a spread.
- D06: `smallCaps` on the party names only. Delivered: party names **and** capacity phrases. Runs
  **14 → 14**, characters **276 → 245** — a count check sees nothing and a character check reports a
  *loss*, while the text shows a *spread*.

**A wider whitelist makes both of those worse, not better**, because it widens what the deviant run
donates to the paragraph **[I — a direct reading of the copy-template mechanism; not measured on a
modified build]**. Today `highlight` and `smallCaps` already ride along on the template; the same
mechanism would then carry `u`, `strike`, `color`, `rFonts`, `vertAlign` and `rStyle` too.

**The only formulation of branch 2 that is safe is per-span property carry-over, and that requires
knowing which source run each English span corresponds to.** Which is the extraction-side computation.
So branch 2 and branch 3 (`span-precise-bold`) are not two branches; they are one, and its precondition
is KS1.

### 1.4 Verdict on the indicative branch order

The indicative order in `Roadmap → Phase 3` is **wrong in three specific respects**, and right about
its first item:

1. **Branch 1 (`run-child-preservation`) is correctly first on severity.** It carries the CRITICAL
   content losses and it is the cheapest high-severity work in the project — contained to one file, no
   schema change, byte-comparable on fixtures. Nothing in A3 argues against it.
2. **Branches 2 and 3 should not exist as separate branches.** They are one change to one data contract,
   and branch 2's stated scope would regress A18. **§1.3.**
3. **Branch 5 (`gate-honesty`, containing C18) is fifth and is a precondition.** It is the only proposed
   work that produces the never-regress instrument the other branches are judged by. **§2.7.**
4. **The register's cluster-A framing — "one fix closes them: carry a whitelist of properties *and*
   children from the matched source run" — should be retired.** It is the sentence that produced the
   mis-scoping. Two fixes, two mechanisms, two files.

**The question as posed offered a choice between opening with extraction and opening with the
whitelist. The measured answer is that they are disjoint and can proceed in parallel** — and if a single
opener must be chosen, severity chooses the whitelist, while *verifiability* chooses the gate.

---

## 2. The six keystones, as alternatives with costs

Wouter, 2026-07-31: *"I would not want to limit myself to small fixes only … I would like to really take
a leap."* These are presented as genuine alternatives, priced. **Four are the review's; two are A3's
additions and are marked.**

### KS1 — The pipeline represents form as *counts and flags*, never as *effects*

**What it is.** There is no model of correspondence between a source run and an English span, and no
computed notion of what a run actually renders as. What exists instead: a flat source string, a flat run
list whose offsets index a *slightly different* string, a flat English string, and an optional span list
carrying two booleans. Everything above that — the template `rPr`, the explicit off-flags, rule 3's 121
lines, A18's selection heuristic, A11's hardcoded override — is improvisation around the gap.

**The same principle has a second face, and naming it is what earns KS1 its scope.** The pipeline
preserves layout *devices* by count and loses their *effect*: tab characters (D1/A3), full-width padding
(D4 — 11 ideographic spaces became 11 ASCII spaces, ~2.75 em where 11 em was intended), empty-paragraph
page breaks (D5 — preserved exactly, rendered inert), `w:br` position (D2). The grader learned the same
lesson independently and it is the register's most-repeated rule: *never score a run property from
element counts — compare the text, then render.* **Cluster D and cluster A's formatting half are the same
error in two dimensions** **[I]**.

**And it has a third face nobody has connected.** `paragraphs.json` cannot say what a paragraph *is*.
That is why `reorder_definitions.py` has to guess where the definitions section is — the register says it
plainly: *"detection only exists because the pipeline throws away something it already knew."* Cluster L
is a data-contract row, not a heuristics row **[I]**.

**What it closes or enables:** A4, **A5**, A7, A10, A11, A12, A13, A14, A17, A18, C13, C20, O1, E12(b),
L2, L3, plus instruction rows **F7, F13, F19, F22** — and the layout face of D1, D2, D4, D5.

**What it costs.**
- `extract_paragraphs.py` gains a capability it has never had: reading `styles.xml` to resolve the
  `pStyle` → `basedOn` chain, `docDefaults`, `w:rStyle`, and (for table paragraphs) table styles. This
  is genuinely fiddly OOXML.
- `apply_translations_textmatch.py`'s rebuild path is replaced, not amended: per-span property
  derivation instead of one deep-copied template.
- The JSON schema changes, which invalidates every worked example in the step docs and every archived
  `paragraphs.json`.
- Rule 3 of `04-translate.md` — **8,028 bytes, 121 lines, 16.8% of the heaviest step doc, three times
  the size of rules 4–14 combined** **[M]** — collapses. That is a benefit, but rewriting it is work.
- `validate_en_runs.py` needs re-purposing (it currently gates *presence*, not *agreement*).

**What it risks.** A computed-formatting emitter that gets the cascade **wrong** is worse than today's
honest guess, because the operator will stop checking. The current design at least forces rule 3's
explicit reasoning. Mitigation is a per-document assertion that computed effective bold/italic matches
the *rendered* source — which is a KS3 instrument.

**What it does NOT close.** Every content-loss row. Every gate row. Every lexicon row.

**Confidence.** That A12/A17/A18/C20 share this cause: **measured** — verified at the line in both
scripts. That fixing it closes them: **inferred** — no modified build has been run.

### KS2 — Apply's structural contract *(A3 addition, not one of the review's four)*

**What it is.** Apply classifies each direct child of a paragraph into keep / rebuild / delete, and the
classification is wrong in four separable ways **[M]**:

- `_run_should_be_preserved()` is a **seven-item whitelist** — `w:br type="page"`, `drawing`, `pict`,
  `fldChar`, `instrText`, `lastRenderedPageBreak`, `tab`. Anything else in a structural-only run is
  deleted (**A-i**).
- `_run_is_text_bearing()` is tested **first**, so a run carrying text *and* a whitelisted child loses
  the child (**A-ii**).
- `w:hyperlink` is deleted wholesale before the whitelist is reached (**A-iii**).
- Two container types are read by extraction (`p.iter()` is recursive) and never written by apply, whose
  loop handles only `w:hyperlink` and `w:r` as direct children: **`w:sdt` and `w:smartTag`** (A16, N1).
  And `repack_docx.py` carries no route for `word/glossary/document.xml` (C19).

**Why it is a keystone and not a bug list.** All four are instances of one decision: *the paragraph is a
list of runs and everything that is not a run is either whitelisted or noise.* OOXML says otherwise —
runs nest inside wrappers, wrappers nest inside content controls, and references are structural-only runs
that carry meaning. **The contract needs inverting: preserve by default, rebuild only what you can
account for.**

**What it closes:** A1, A2, A8, A9, A16, N1, C19, C17, C16, F27, F16 — **and A3 only PARTIALLY.**
*(Corrected 2026-09-02, on building it. **A6 was never reachable by this option at all** and has moved to
branches 15–17: glued bullets are a different paragraph shape. **A3 divides:** the instances whose tab
position is provable from the source closed on branch 6's two slices — D06's table of contents and D01's
doubled tabs — and D02's tables, D05's hanging-indent notices clause and D11's mid-phrase tabs did not,
because their boundaries cannot be recovered from one unbroken English string. Those need branch 15's
per-run English. **This cell claimed a clean thirteen and the truth is eleven, one partial and one moved**,
which is the closure-claim direction §2.4 item 6 of the charter is about.)*
**Cost:** one file (plus a repack flag). No schema change. Byte-comparable on synthetic fixtures.
**Risk:** low, and it is the only candidate where that is true.
**Does NOT close:** anything in A-format.
**Confidence:** the mechanisms are **measured in code**; the closure claim is **cited** (the register's
three-mechanism decomposition, verified here line by line).

### KS3 — The gate substrate: everything is checked against the JSON, not against the deliverable

**What it is.** Every gate reads either `paragraphs.json` (so it cannot see what apply and `post_process`
did) or word tokens (so it cannot see order, punctuation, whitespace or formatting). `validate_apply
--strict` compares **token sets** — not sequences, not multisets — and polices only *missing* tokens,
never *extra* ones (C1). `quality_check.py` has no `sys.exit` for the issues case (C3). Hard Rule 3
describes a coverage gate that does not exist — **verified: zero occurrences of any coverage check in
`apply_translations_textmatch.py`** (C5) **[M]**.

**The proposal already exists and it is the operator's**: C18 — reconstruct the accept-all and reject-all
views **from the final `document.xml`** and diff them against the declared translations; extend with an
aux-part **content** diff and a source-language sweep over **every** part.

**What it closes or detects:** the 13 gate-substrate C-rows, all 9 of G, all 3 of S, L1/L4, E4, J1 and M1 —
and, just as importantly, it is the *detector* for A1, A2, A15, B1, B3, B7, C17, C19, which today are
caught only when an operator renders the page and looks.

**Cost:** one new script plus wiring; no change to the data model; no change to translation behaviour.
**Risk:** low. The one real risk is scope creep into a second grader.
**Its distinct property, and the reason it is not merely fifth in a list:** every other candidate fixes
what we already found. **KS3 changes what the project can find next time**, and it is the only route to
the scripted never-regress gate CLAUDE.md requires and cannot currently enforce.

### KS4 — The lexicon layer has no dimension for document apparatus

**What it is.** The lexicons are organised as *legal domain × language*. Document furniture — the title
block, the place-and-date execution line, the attestation, signature-block labels, section symbols,
numbering words, cross-reference conventions, editorial notices — belongs to **neither** axis, so no
amount of domain scoping reaches it. E7's measurement is the proof: sweeping all 15 references and all
154 sub-lexicons for the dating label and its ten siblings returns **zero hits in every language**, and
`Done at` appears **nowhere in the 198-file tree** — **re-verified here [M]**.

**Two further measurements sharpen it.**
- The skill's **richest store of furniture vocabulary is locked inside a script**: `translate_headers_footers.py`
  carries **221 phrase entries across NINE language maps** (Hungarian 43, Italian 25, French 23, German 21,
  Spanish 22, Portuguese 22, Dutch 22, Polish 22, Finnish 21) **[M]**. *(**Correction to F31c**, which says
  eight languages. It is nine. The 221 total is exactly right.)* The map's own comment scopes it to
  headers, so a body translator never reads it — a *de facto* thirteenth lexicon domain in `scripts/`.
- The section symbol returns **zero hits across `SKILL.md` and all eight step docs** — re-verified
  here **[M]** (E8).

**What it closes:** E7–E12, F17 (numeric locale is the same class: a universal convention with no home),
F31, F33, and the E1/E2/E3/E6 coverage half if a term→file index is built.
**Cost:** content authoring, not code — the one candidate that cannot be closed by structure alone. Plus
one genuine structural decision: **does furniture become a third axis (a `furniture` reference file), or a
section inside `general-legal.md`, or a promoted lexicon built from the script map?**
**Risk:** the failure mode is writing it as a list of strings. E7 already proved a flat row cannot express
a place marked by a case ending, and E9 already proved the rule must be about a *class* of text.
**Its distinct property:** it is the only candidate that touches criteria 1 and 2 — which already score 9
everywhere — from the direction Wouter's review says actually matters.

### KS5 — The instruction substrate: no single authority, no conflict rule, no sanctioned exceptions, no declared modes

**What it is.** Four separable gaps that between them own **35 rows** — 23 of the 30 F-rows, all of H and
all of K, plus C5/C7, E5/E10, A15, L5 and R1:

- **No single authority per convention.** E10: statute-citation form is prescribed in three domain
  references that contradict each other while `general-legal.md` is silent. E5: two sub-lexicons in the
  same layer disagree and the priority rule covers only cross-layer conflicts.
- **No conflict-resolution rule.** SKILL.md's lexicon priority resolves sub-lexicon vs reference and
  nothing else.
- **No sanctioned way out.** Three **closed loops** (F28, F30, F33) are mandatory requirements that
  cannot be met. A15 and D3 are the same shape from the architecture side: the golden rule forbids the
  only available repair and there is **no channel for "known consequence, accepted and disclosed"**.
  Cluster K is the cultural half — nothing tells an operator a gate can be wrong *in scope*.
- **No declared modes.** H3 (source == target) and L5 (image-only source) are input *classes* the
  pipeline cannot express. The pipeline has exactly one mode.

**A3 adds one measurement to F23, and it makes the row sharper.** The ground truth is that apply
auto-invokes **five** validators — `validate_en_runs`, `validate_translations`, `validate_segment_shapes`
(TC), `validate_reject_all` (TC), and `validate_apply --strict` post-write **[M]**. SKILL.md's anti-drift
safeguard 3 names four and omits `validate_translations`; SKILL.md's Scripts-reference row names four and
omits `validate_en_runs`; `04b-translate-gates.md` says five. **The step doc is the only one of the three
that is right, and both wrong statements are in the always-loaded file** — while the Pre-step checkpoint
makes naming them from memory a STOP condition **[M]**.

**Cost:** most rows are one-line edits. The *structural* version — one authority per convention, a stated
precedence rule, a sanctioned-exception channel, and declared modes — is a real design decision and the
only part that belongs in a "leap".
**Risk:** the cheap version is nearly free and the expensive version is nearly all judgement. The danger is
doing the cheap version and calling the cluster closed while the three closed loops remain unresolvable.

### KS6 — `post_process`'s authority to overwrite faithful output *(A3 addition, not one of the review's four)*

**What it is.** A **mandatory, non-configurable** rewriting stage that runs **downstream of every content
gate** and upstream of only a token-set check. Eight of its passes are documented as altering faithful text
unasked (B1, B2, B3, B4, B7, B8, plus F29's Annex→Schedule and the terminology-table override at B5/B6).
Two of its rules are tuned to one template family and misfire elsewhere without saying so (B7's skip-list is
Italian style names; F29). No flag disables any of it.

**Why it is a keystone rather than eight bugs.** It is one design decision — *the pipeline imposes house
convention by script* — colliding with one stated principle: *fidelity to the source author's formatting
choices beats cosmetic harmonisation.* D5 and B7 together state it best: **the skill imposes a page break
the source never asked for and fails to preserve the one the source made by hand. It has an opinion about
pagination where it should have none, and none where it should have one.**

**The structural question Step B has to answer is not "which passes to fix" but "should this stage have an
opinion at all, and if so who authorises it".** Three shapes exist: keep it mandatory and fix each pass;
make every opinionated pass advisory (report, do not rewrite) with the operator deciding; or split it into a
mandatory *mechanical* half (spacing, drift) and an optional *stylistic* half.

**Cost:** one file, but a behaviour change on every document, so it must be re-graded.
**Risk:** B1's evidence is the strongest in the register — 38 italic spans destroyed on D05, isolated by
comparing `doc_pre_postprocess.xml` against the deliverable — so this is not a marginal call.
**Note:** the isolation technique that produced that evidence is itself the cheapest possible version of KS3.

### 2.7 How they compose — one fact, not a preference

**KS3 is the instrument by which KS1, KS2 and KS6 are judged.** This is not a ranking argument; it is a
consequence of two measured facts:

1. **The never-regress rule is unenforceable today.** Grading is manual, LLM-driven and non-deterministic;
   P23 measured that two runs of one document differ linguistically in 10 of 24 paragraphs while being
   *mechanically identical*. So an LLM re-grade cannot be the regression instrument.
2. **KS1, KS2 and KS6 all change formatting or structure**, and the register's own repeated lesson is that
   run-property changes are invisible to count-based checks in **both** directions.

Therefore: whichever branch Step B opens with, **the mechanical comparison has to exist before its result
can be believed.** KS3's C18 is that comparison plus a great deal more.

The other composition facts, stated without prescribing an order:

- **KS1 and KS2 are disjoint** — no shared code path, no shared row. They can proceed in parallel.
- **KS1 is a precondition for a safe branch 2/3** (§1.3) and for C20's check.
- **KS1 also closes L2/L3** if the data contract gains a `role`/`definitions_range` field — which is the
  register's own option 2 for cluster L, arrived at from a different direction.
- **KS4 is independent of all of them** and is the only one that needs writing rather than coding.
- **KS6 is independent but must be re-graded**, so it wants KS3 first more than the others do.
- **KS5's cheap half is independent of everything** and includes the cheapest fix in the project
  (cluster K's one paragraph).

### 2.9 The six on one page — yield against cost

*Added after Wouter asked whether this document lets us judge the **most efficient** changes. The first
draft priced each keystone in prose but never put them side by side, so it supported "which is causal"
and not "which is worth doing first". Cost bands are my estimate and are the least reliable column here;
the row counts and the dependencies are measured.*

| | rows closed | cost | risk | what it unblocks | what it leaves untouched |
|---|---|---|---|---|---|
| **KS2** apply's structural contract | **13** — incl. every CRITICAL content loss | **low** — one file, no schema change, byte-comparable on fixtures | **low** | nothing depends on it | all formatting |
| **KS3** gate substrate | **30** | **low-medium** — one new script plus wiring | **low** | **verification for KS1, KS2 and KS6** | nothing it can fix itself |
| **KS5** instruction substrate | **35** | **low per row**, high for the four structural parts (authority, precedence, exceptions, modes) | **low** for the edits; the mode work is a design decision | the mode work unblocks the time problem (§3.4) | all code |
| **KS6** `post_process`'s authority | **8** | **medium** — one file, but behaviour changes on every document | **medium** — needs a full re-grade | nothing | all of A |
| **KS1** form as effects | **25** | **HIGH** — new capability in extraction, apply's rebuild replaced, JSON schema changes, rule 3 rewritten | **HIGH** — a wrong cascade is worse than today's honest guess | a safe branch 2/3; C20's check; cluster L's guessing | all content loss |
| **KS4** furniture dimension | **10** | **medium** — writing, not coding | **low**, but easy to write badly (E7, E9 both show why) | nothing | all code |

**Read the table with three cautions.** (i) *Rows closed* is not value — KS2's 13 rows include the lost
footnote, the fourteen unreachable comments and untranslated source text on page one, while several of
KS5's 35 are one-line wording fixes. (ii) *Cost* is judged from what the change touches, not from an
estimate of effort I have no basis for. (iii) **The only ordering constraint that is a measured fact
rather than a preference is KS3's** — §2.7.

**What the table makes visible that the prose did not:** the two cheapest keystones (KS2, KS3) together
close **43 rows including every CRITICAL one**, need no schema change, and are independently testable —
and the most expensive one (KS1) closes 25 and cannot be verified without KS3 existing first.

### 2.8 The rebuild question — what a rebuild would and would not touch

Because Step B is explicitly open to a rebuild, A3 should say plainly what a rebuild would buy.

**The golden rule is not the problem and should not be on the table.** Original-as-base with text matching
is measured to work: zero style/numbering mismatches across every tested document, and P23 shows the
pipeline's structural behaviour is *deterministic* across two independent runs of one document. Every
failure in this register sits in the **run-level layer beneath** the golden rule, not in the rule.

**The 11-step structure is not the problem either.** F21 shows the *packaging* of steps into eight files is
awkward and F23 shows the taxonomy is inconsistently documented, but no defect in the register is caused by
there being eleven steps.

**What a genuine "leap" would replace is the paragraph data contract** — `runs` / `en_runs` / `text` /
`en` / `en_segments` — with a span model that carries (a) effective computed formatting per source span,
(b) a source-span reference on each English span, and (c) declared roles and ranges. That is KS1 at full
scope. It keeps the golden rule, keeps the 11 steps, keeps every gate, and is the only change in this
document that would let branch 2 be built safely, collapse rule 3, close cluster L's guessing, and make
C20's check possible — all from one change.

**And one honest counter-argument to weigh in Step B:** it invalidates every worked example in the step
docs and every archived artefact, and it is the change most likely to introduce a new class of defect into
a pipeline that currently scores 9 on translation quality. The whole project's discipline says *change one
thing, re-grade, compare*. A full data-contract replacement is the opposite of that.

---

## 3. What the current structure COSTS — context, time, redundancy

### 3.1 Measured

Token figures are **chars ÷ 4**, the conventional estimate; a words × 1.35 cross-check runs 20–25% lower
(e.g. SKILL.md 14,317 vs 10,900). Both are given where the conclusion could turn on it. It does not.

**The tree** **[M]**:

| directory | UK files | UK bytes | US files | US bytes |
|---|---|---|---|---|
| `SKILL.md` | 1 | 57,269 | 1 | 57,532 |
| `skill-docs/` | 8 | 128,106 | 8 | 131,115 |
| `references/` | 15 | 444,766 | 15 | 446,998 |
| `scripts/` | 20 | 518,726 | 20 | 525,629 |
| `sub-lexicons/` | 154 | 2,502,968 | 154 | 2,506,476 |
| **total** | **198** | **3,651,835** | **198** | **3,667,750** |

**Always on** — `SKILL.md`, re-read per document and on every compaction-resume: **57,269 bytes ≈ 14,300
tokens** (UK).

**Per step** — the step doc, read in full on arrival:

| step | file | bytes | ~tokens |
|---|---|---|---|
| 1+2 | `01-setup-and-extract.md` | 10,168 | 2,542 |
| 3+3b | `03-lexicons-and-segments.md` | 14,632 | 3,658 |
| **4** | **`04-translate.md`** | **47,707** | **11,927** |
| 4b+4c+4d | `04b-translate-gates.md` | 7,019 | 1,755 |
| 5 | `05-apply.md` | 5,255 | 1,314 |
| 6+7 | `06-postprocess-and-reorder.md` | 12,814 | 3,204 |
| 8+9 | `08-aux-and-quality.md` | 15,905 | 3,976 |
| 10+11 | `10-repack-and-validate.md` | 14,606 | 3,652 |
| | **all eight** | **128,106** | **32,026** |

**Step 3's lexicon load** — `general-legal.md` plus each applicable domain reference plus the language
sub-lexicons, all *"in full, end-to-end"* (rules 1–3 of Step 3):

| profile | references | sub-lexicons | total | ~tokens |
|---|---|---|---|---|
| light — 1 domain, 4 files | 2 → 40,981 | 2 → 20,900 | 61,881 | 15,470 |
| **typical — 2 domains, 6 files (A1's observed maximum, T5c)** | 3 → 75,825 | 3 → 62,553 | **138,378** | **34,594** |
| heavy — 3 domains, 8 files (beyond anything A1 observed) | 4 → 122,062 | 4 → 90,500 | 212,562 | 53,140 |

**The peak — Step 4, everything nominally live, skill-side only:**

| profile | bytes | ~tokens | share of the 1M window |
|---|---|---|---|
| light | 181,489 | 45,372 | 4.5% |
| **typical** | **257,986** | **64,496** | **6.4%** |
| heavy | 332,170 | 83,042 | 8.3% |

Composition of the typical peak: lexicons **53.6%**, SKILL.md 22.2%, `04-translate.md` 18.5%,
`03-lexicons` 5.7%.

### 3.2 What follows — and it re-motivates the whole file-size strand

**Context is not the constraint.** At the heaviest lexicon load A1 observed the skill occupies **6.4%** of
the Opus 5 window before a single paragraph of document text — **8.3%** on a heavier profile than any A1
run, and roughly a quarter less on the lower token estimate. Charter
observations 1 and 2 are correct as measurements — SKILL.md *is* 57 KB and always-on, `04-translate.md`
*is* the second-largest thing loaded at the worst moment — but **as context arguments they are answered.**
Twelve A1 runs said the same thing from the other side: every operator reported context was never the
binding constraint and attention was (P4, P18, T3).

**So the file-size work should not be motivated by tokens. It has two other motivations and both are
real:**

1. **Attention and findability.** F23's three-way contradiction, F31's two devices documented where nobody
   looks, and rule 3's 121 lines are not context problems; they are *retrieval* problems inside a document
   the operator has genuinely read. The Common-Pitfalls catalogue is **18,574 bytes — 32.4% of SKILL.md**
   **[M]**, 17 sub-sections deep, and it is the natural place to look for a structural answer.
2. **Install truncation.** §3.3.

**And one thing the inventory settles negatively: do not cut the lexicons.** They are 53.6% of the peak and
therefore the only place a real cut could come from — and P5, P17 and T5(c) all measured that full-lexicon
reads pay for themselves, including the third read of the file the operator was most tempted to skip.
CLAUDE.md already states the rule; the inventory now gives it a number to defend.

### 3.3 The install cap — verified, and the number the project has been using is the wrong one

**Charter goal (iv) asks A3 to verify the ~126,865-byte figure. It does not hold up, and the real story is
more useful.** **[M]**

- **`126,865` is not an observation.** It enters at rev30 and is thereafter always described as *"the
  previously reported install-truncation point"*. Every size check from rev33 to rev39 compares against it
  and reports comfort.
- **`55,466` IS an observation.** The rev27 changelog: *"The install pipeline was observed cutting at byte
  55,466"* on `apply_translations_textmatch.py`, at *"content-deterministic byte positions"*. rev27 trimmed
  that file from 65,915 to ~57.4 KB; **rev29 exists solely to bring it back below 55 KB, and got it to
  54,617.**
- **`extract_paragraphs.py` still carries a comment recording a truncation position inside itself** —
  *"var renamed pattern_re to shift content past the byte position where install pipeline was observed
  truncating extract_paragraphs.py"* — and that file is only **27,154 bytes UK / 27,153 US** **[M]**. So the phenomenon was
  observed on at least two files at very different sizes, which is consistent with rev27's
  "content-deterministic" wording and **inconsistent with a simple byte cap** **[I]**.

**Measured against each threshold today:**

| threshold | UK files over | US files over |
|---|---|---|
| 126,865 (the figure in use) | **0** | **0** |
| 55,466 (the only observed cut) | **3** | **3** |

| file | UK | US | over the observed cut by |
|---|---|---|---|
| `scripts/apply_translations_textmatch.py` | 58,714 | 58,713 | +3,248 / +3,247 |
| `SKILL.md` | 57,269 | 57,532 | +1,803 / +2,066 |
| `scripts/post_process.py` | 56,188 | 60,271 | +722 / +4,805 |

**`apply_translations_textmatch.py` is 4,097 bytes larger than the size rev29 trimmed it to for exactly this
reason.** The discipline was real, it worked, and it was silently abandoned when the comparison switched to
the larger number.

**Detection coverage, measured [M]:**

| class | files | with integrity sentinel | unprotected |
|---|---|---|---|
| `SKILL.md` | 1 | 0 | **1** |
| `skill-docs/` | 8 | 1 | 7 |
| `references/` | 15 | 0 | 15 |
| `scripts/` | 20 | **20** | 0 |
| `sub-lexicons/` | 154 | 0 | 154 |
| **total** | **198** | **21** | **177 (89.4% of files, 85.4% of bytes)** |

So the charter's framing — *"only the 20 Python scripts have integrity checks; a truncated lexicon or step
doc is invisible"* — is confirmed and can now be stated exactly. **The single sharpest way to put goal (iv):
`SKILL.md` carries the five Hard Rules, is loaded on every document and every compaction-resume, sits 1,803
bytes past the only truncation position ever observed, and has no integrity check at all.**

*(Anti-drift safeguard 6 in SKILL.md says "Every script in the skill carries the integrity check". That is
true — 20 of 20 **[M]**. Of the **178 non-scripts, 177 are unprotected** — the single exception is
`skill-docs/08-aux-and-quality.md`, which carries a sentinel for reasons nothing in the tree explains — and
nothing anywhere says so.)*

**What A3 concludes for goal (iv), without choosing the fix:** the detection mechanism did not "degrade" —
it was rolled out to every script at rev36 and truncation-tested at 50/75/90/99%. What degraded is the
**size discipline** (measured against the wrong threshold) and what was never built is **coverage of the
85% of the tree that carries the translation knowledge**. Those are two different pieces of work.

### 3.4 Where the time goes — 25 minutes of ceremony and 2.4 seconds a paragraph

*Added after Wouter's question: "anything over 20 minutes is actually really, really long for a
translation." The first draft quoted the 18–50 minute range as a fact about the skill and never asked
where it went. It is answerable from the A1 logs, so here it is answered.*

**Method, and a correction to my own first attempt.** `temp/a3_timing.py` reads the twelve raw `.jsonl`
logs and re-derives the per-step timings, rather than copying the analyser's printed tables. My first
version used its own rules and disagreed with the standing instrument on every document; it is now aligned
to `analyse_log.py` exactly — a 300-second interruption threshold, each gap attributed to the step of the
record that **ends** it, and one time basis per log (`epoch` only if every record has it, otherwise `ts`).
**All twelve ACTIVE figures now reproduce the analyser's to the decimal** — which is the cross-check that
makes the decomposition below trustworthy. *(The two errors are recorded at §9.2: forward attribution
under-reported every run by 10–45%, and using `epoch` unconditionally silently dropped 30 of one log's
151 records.)*

**Fixed overhead against document size** **[M]**:

| doc | paragraphs | ACTIVE min | seconds per paragraph |
|---|---|---|---|
| D01 | 24 | 20.6 | 51.6 |
| D11 | 43 | 25.6 | 35.7 |
| D10 | 45 | 17.8 | 23.7 |
| D08 | 57 | 27.6 | 29.0 |
| D09 | 96 | 27.3 | 17.1 |
| D07 | 97 | 35.0 | 21.7 |
| D03 | 98 | 33.1 | 20.3 |
| D03B | 98 | 32.0 | 19.6 |
| D04 | 137 | 33.2 | 14.5 |
| D05 | 241 | 38.8 | 9.7 |
| D02 | 316 | 28.7 | 5.4 |
| D06 | 613 | 49.6 | 4.9 |

**Least squares over all twelve: `minutes = 24.5 + 0.040 × paragraphs`, R² = 0.64** — about **25 minutes
of fixed overhead and 2.4 seconds per paragraph**. *(Refitting from the raw seconds rather than from the
rounded figures in the table above gives 24.6. The difference is far inside the uncertainty of an R²=0.64
fit on twelve points, and the audit caught me quoting the second decimal as though it meant something —
so the number to carry is **"about 25 minutes"**, not 24.5 or 24.6.)* At 24 paragraphs the fixed part is **96%** of the run;
at 613 it is still **50%**.

**And the model-free version, which needs no regression and cannot be argued with: the largest document in
the corpus has 26× the paragraphs of the smallest and took 2.4× the time.** 24 paragraphs → 20.6 minutes;
613 paragraphs → 49.6 minutes.

**Where the 369 aggregate minutes go** **[M]** — twelve runs, per step:

| group | minutes | share |
|---|---|---|
| **TRANSLATION** — lexicons, TC scaffold, translate, cross-refs | 157.6 | **42.7%** |
| APPLY + REWRITE — apply, post-process, reorder, repack | 68.6 | 18.6% |
| SETUP + EXTRACT + AUX | 68.4 | 18.5% |
| FINAL VALIDATE / RENDER | 39.1 | 10.6% |
| GATES — per-batch, lexicon compliance, quality, diligence | 35.7 | 9.7% |

Largest single steps: `04-translate` **32.9%**, `11-validate` 10.6%, `05-apply` 10.2%, `02-extract` 6.8%,
`03-lexicons` 5.7%, `01-setup` 5.4%, `06-postprocess` 5.2%, `08-aux` 4.9%.

**Six conclusions, and the first is the one that answers the question.**

1. **The complaint is right, and the cause is structural rather than slow work.** Translating is 43% of
   the time; **57% is the pipeline around it.** On a short document that ratio is far worse — at 24
   paragraphs, 96% of a 20-minute run is fixed cost. **The skill has one gear**, and it runs an
   eleven-step, ~50-invocation ceremony over a two-page power of attorney and a 613-paragraph
   contract alike.
2. **Script execution is not the cost and never was.** Total Python time is **3.4 to 21.4 seconds per
   run** against 18–50 minutes — 0–1%, confirming P-cluster's finding from a second direction. **No
   optimisation of the Python can move this.** What costs time is the number of sequential model
   round-trips: **603 step invocations across twelve runs, ~50 per document, of which 85 (14%) exited
   non-zero.**
3. **The register already contains the measurement that proves the point.** H3: an already-English
   document took **35 minutes and 28 commands to change 11 paragraphs**, because the eleven steps ran in
   full over a document that needed a variant conversion. That is the fixed overhead with the variable
   part removed, and it is the clearest single argument for KS5's declared-mode gap being a *time*
   problem as well as a correctness one.
4. **Do not cut the final validate.** `11-validate` is 10.6% of all time and it is the render-and-compare
   that A1 records as producing or confirming the top finding on **every** document. It is the best-value
   ten minutes in the pipeline.
5. **Do not cut the lexicon reads either.** `03-lexicons` is 5.7% — about 90 seconds a document — and P5,
   P17 and T5(c) all measured that reading them in full pays. **The two things most often proposed as
   savings are together 16% of the time and both earn it.**
6. **The savings are in rework and in ceremony, which is to say: in the defects already in the register.**
   Every gate cycle spent on a false positive (cluster G: nine warnings, nine false, zero real on one
   document), every re-apply forced because *"the pipeline cannot re-apply a single paragraph"* (F28: six
   wrapped invocations to change one line), every block from a validator that disagrees with itself across
   three invocations (C15) is time. **Fixing the register makes the skill faster; there is no separate
   efficiency workstream.**

**What A3 can and cannot say here, stated plainly.** It can decompose the time and it can show the fixed
overhead dominates. **It cannot isolate how much of `04-translate`'s 121 minutes is genuine first-pass
translation and how much is re-translation caused by a defect downstream** — the logs record invocations,
not intent. **[I]** That needs a controlled run, and it is the one measurement Step C could add cheaply:
instrument the harness to mark an invocation as *first pass* or *rework*.

**One honest tension for Step B to resolve, because it is a product decision and not a technical one.**
The charter sells the runtime as a feature — *"deliberately slower and larger … minutes, not seconds"* —
and for a 613-paragraph contract at 4.9 seconds a paragraph that is entirely defensible. **For a
24-paragraph power of attorney at 51.6 seconds a paragraph it is not**, and no amount of describing it as
thoroughness will make a lawyer feel otherwise. The measured answer is not "make the skill faster" but
**"give it more than one gear"** — which is the same declared-mode change KS5 already needs for H3 and L5.

**ADDED 2026-10-19 — STEP 13's SUB-STEP 13.1: WHERE A SHORT RUN'S MINUTES GO, PER SKILL STEP, AND HOW MUCH OF
THE FIXED COST IS THE TEST HARNESS'S OWN PAPERWORK** **[M]** *(the gear's design is Wouter's decision, to be
put to him with this table; his answer goes to `DECISIONS-LOG.md`)*

**Method — this section's rule, not a new one.** `temp/s1019b_gear_measure.py`, gitignored and never
committed, applies the 300-second interruption threshold and books each gap to the step of the record that
ends it, over each document's graded log as `tools/gate_replay.py` picks it, by its published command count;
it prints step ids and numbers only. **Its controls:** thirteen planted on a synthetic log, every one fired;
every run's ACTIVE minutes reproduce the table above to the decimal, 12 of 12; and the stages' fixed parts
below add to the whole fit's 24.55 minutes exactly. `temp/s1019b_gear_table.py` generated this table from
the same reading — none of it is typed.

| stage — the skill steps in it | D01 · 24 paragraphs | D11 · 43 paragraphs | D10 · 45 paragraphs | D06 · 613 paragraphs | fixed part, all 12 runs |
|---|---|---|---|---|---|
| setting up and extracting — `01-setup`, `02-extract` and the reading before them | 3.5 | 2.6 | 4.0 | 6.4 | 3.5 |
| the lexicons — `03-lexicons`, `03b-scaffold` | 0.7 | 5.4 | 1.0 | 1.8 | 2.8 |
| translating — `04-translate` | 9.2 | 4.4 | 6.8 | 19.6 | 7.2 |
| the per-batch checks — `04b-validate`, `04c-crossrefs`, `04d-lexicon-compliance` | 0.4 | 2.6 | 0.5 | 4.1 | 1.1 |
| putting the English back — `05-apply` to `08-aux`, and `10-repack` | 2.9 | 6.2 | 2.2 | 7.5 | 6.5 |
| quality and diligence — `09-quality`, `11a-diligence` | 1.2 | 1.8 | 0.6 | 2.7 | 1.1 |
| the final validate and render — `11-validate` | 2.8 | 2.5 | 2.7 | 7.6 | 2.4 |
| **all of it — ACTIVE** | **20.6** | **25.6** | **17.8** | **49.6** | **24.6** |
| of which ends at the harness's own paperwork | 9.6 · 47% | 14.1 · 55% | 6.3 · 35% | 24.2 · 49% | — |
| repair after a failed check, floor to ceiling | 0.3–0.3 | 1.2–2.7 | 0.0–0.6 | 2.3–20.7 | — |
| the script's share | 0.3% | 0.2% | 0.4% | 0.7% | — |

*Each figure is rounded once, so a column's stages can miss its ACTIVE figure by 0.1. A stage's fixed part is
its least-squares intercept over all twelve runs — indicative only, the whole fit's R² being 0.64.*

**Five things the table says.**

1. **No single step holds the fixed cost.** Translating's own fixed part, about 7 minutes, is the largest;
   no other single step's is above 3 minutes — the largest, `05-apply` at 2.9, sits inside the 6.5 of
   putting the English back. The fixed cost is spread across the pipeline.
2. **Repair is not where a short run's time goes:** at most 0.3, 2.7 and 0.6 minutes after a failed check
   on the three short runs. The logs cannot tell a repair from the re-translation it prompts, so the floor
   leaves out any window holding new translating and the ceiling counts every window.
3. **The script's share is under 1% on every one of the four runs** — 0.2% to 0.7%, as conclusion 2 above
   found. The Python is not the cost.
4. **Between 28% and 55% of every run's active time ends at a record the A1 harness had the operator write**
   — across all twelve 43.2%: the forensic notes 33.1%, the journal 5.6%, the compliance record 4.3%, the snapshot
   0.3%. A user's run writes none of them, but not all of that time is overhead: the model's reading of a
   step's output precedes the note and would happen without it, and the compliance record LOGS the skill's
   own end-of-step *Internal compliance check*, which a user's run works through too. Taken out entirely,
   the fit falls from 24.6 fixed minutes and 2.40 seconds a paragraph to **14.3 and 1.25**. **So a user's
   fixed cost lies between about 14 and about 25 minutes, and these logs cannot say where** — the
   *"25 minutes of fixed overhead"* above is its ceiling, not its measure.
5. **All twelve runs date from July 2026**, before the repository existed and so before any of phase 2's
   steps changed the gates, apply and the tidy-up script: a gear designed on them is designed on the old
   pipeline.
6. **PHASE 3, 2026-12-14 — D10 WITHOUT A HARNESS, TIMED: 12 MINUTES 33 SECONDS** *(dated addition; step 13's
   runtime evidence, per `PLAN-3-cowork-test.md` step 2)*. Run 7: the Guarantee (Polish), 45 paragraphs, UK, in
   Cowork at `extra` thinking on the installed phase-3 build, the operator printing the clock with `date` at the start
   of each skill step and at delivery, on a heavily loaded machine. **Against July's 17.8 ACTIVE minutes for the same
   document with the A1 harness**, and below the fit's harness-free estimate of about 15 minutes at 45 paragraphs
   (14.3 fixed plus 1.25 seconds a paragraph, conclusion 4). By the stages of the table above, each the gap from one
   printed step start to the next — so model time before a print counts to the step before it:

   | stage — the skill steps in it | minutes |
   |---|---|
   | setting up and extracting — Steps 1 and 2 | 0.5 |
   | the lexicons — Steps 3 and 3b (3b not applicable; the window to Step 4's print is 2.0 of it) | 3.5 |
   | translating — Step 4, batches of 35 and 10 | 0.4 |
   | the per-batch checks — Steps 4b, 4c, 4d | 0.6 |
   | putting the English back — Steps 5 to 8 and 10, with one re-run of 5 to 10 for a lost highlight | 1.8 |
   | quality — Step 9, its rule-5a working copy for register G15 included | 2.0 |
   | the final validate, render and delivery notes — Step 11 to delivery | 3.8 |
   | **all of it** | **12.6** |

   **Three cautions.** It is ONE run, with no harness and so none of its paperwork, which conclusion 4 put at 28 to 55
   per cent of a July run's active time; a step's start is the operator's own print, so the 0.4 minutes beside
   translating almost certainly sit in the 2.0 before Step 4's print, where nothing else was to be done; and Step 9's
   2.0 minutes are G15's false positive, a cost a fixed check would not pay. **What it does show:** on today's pipeline,
   a short document runs in about 12 to 13 minutes, of which Step 11 and the reading before translating are the
   largest parts; with no harness, the script's share was not measured.

### 3.5 Redundancy and over-engineering — the answer is capabilities, not files

*Added after Wouter asked whether A3 had looked for redundant or over-engineered elements. It had not,
and it should have: goal (i) asks in terms for the scaffolding to be analysed **"for redundancy"**. This
is A3's scope, not Step B's.*

**Start with the negative results, because three popular suspicions are wrong** **[M]**:

- **The 154 sub-lexicons are not redundancy.** Every one of the 14 domains has both a reference and a
  sub-lexicon layer except `trading-capital-markets`, whose absence is documented and deliberate. There
  is no orphan, no duplicate, no unused domain.
- **There are no dead scripts.** All 20 are reachable. Four never appear in a command line across twelve
  runs — `validate_en_runs`, `strip_noop_tracked_changes`, `source_language_markers` and
  `clean_conversion_artifacts` — but the first three are **auto-invoked from inside other scripts** and
  the fourth applies only to a legacy `.doc`, where the one operator who met it refused to run it for the
  reason F12 records. *(That last one is a test-coverage gap, not redundancy: a mandatory script has
  never actually run in this project's evidence base.)*
- **SKILL.md and the step docs do not repeat each other.** Exact-block duplication across those nine files
  is **7,397 bytes, 4.0%**, and it is **entirely two deliberate boilerplate blocks**: the 659-character
  Pre-flight banner on all 8 step docs, and the 464-character Internal compliance check on 7 of 8. Both
  are anti-drift devices doing their job. *(This measures verbatim blocks only. Paraphrase-level
  redundancy is not measurable this way and I have not measured it — an honest gap.)*

**Now the positive result, and it is the useful one. The redundancy is in CAPABILITIES, not in files —
and the duplicated implementations disagree with each other, which is what several clusters record as
defects** **[M]**:

| capability | implementations | evidence, and which cluster records the disagreement |
|---|---|---|
| **source-language detection** | **4 measured in a run**, 5 by static inspection | **S1 is ground truth, not a grep**: on one document `lexicon_compliance` said *finnish*, `apply_translations_textmatch` said *polish*, `translate_numbering` said *french* and `quality_check` said *polish* — **four components, three different wrong answers, every one printing CLEAN or PASSED** |
| **source-language remnant scan** | **4** | S1's "five clean reports"; C2 (no month names or date shapes), C9, A16 (the scan built for content controls was blinded by a misdetected language) |
| **bold / italic read from the XML** | **3** — `extract_paragraphs`, `apply_translations_textmatch`, `translate_headers_footers` | A12, A17, A18, F7, F13, F22 — **the largest cluster in the project is about this one question being answered wrongly**, and it is answered in three places |
| **UK/US spelling table** | **2** | **V1** — the two copies have drifted apart: 37 rules against 60, and 34 against 91 |
| *named word tokeniser* | **1** — `validate_apply` | **a POSITIVE, and worth stating: C1's token-set defect — the master cause of cluster C — lives in exactly one implementation, so its fix lands in one place** |
| *integrity sentinel* | 20 | deliberate and correct — goal (iv) |

> **A methodological caution I earned twice in this session, and it belongs in the section rather than in
> a footnote.** My first count of these capabilities gave 7 / 6 / 4 / 4 / 2; a second pattern gave
> 4 / 5 / 3 / 1 / 2. **A grep over source counts a mechanism wherever a message merely describes it** —
> `validate_en_runs.py` "reads bold" only because its BLOCK banner quotes `<w:b w:val="0"/>`. The figures
> above are measured with **all string literals stripped**, and anchored on **run-measured** evidence
> wherever a real run supplies it. **Where the two disagree, the run wins.** This is the register's own
> rule about heuristics — *validate a heuristic against ground truth before trusting it* — applied to my
> own instrument, and it is the reason this table is smaller than my first draft's.

**The structural statement: there is no shared library. Twenty standalone scripts, each re-implementing
what it needs.** That is the over-engineering, and it is not a tidiness point — it is why a fix has to
land in three or four places to be complete, and why the copies have diverged. It maps directly onto the
keystones: the **three bold readers are KS1**, the **four detectors and four remnant scanners are KS3**,
the **two spelling tables are the variant question (§4)**.

**So the verdict on over-engineering is not what the question expected.** The skill is **not** over-built
in file count, step count, or script count — the 154 small lexicons are the context design working, the
eleven steps are not the problem, and no script is dead. It is over-built in **independent
re-implementation of four shared capabilities — thirteen implementations of four things** — and *that*
redundancy is expensive twice over: once in maintenance, and once in every defect where two copies answer
the same question differently. **The counter-example is the one that shows the fix works: there is exactly
one word tokeniser, and C1, the master cause of the whole gate cluster, is therefore a one-place fix.**

**One thing this section deliberately does not conclude.** *"Extract a shared library"* is an obvious
response and it is a **Step B decision, not an A3 finding** — it would touch every script, it is exactly
the kind of change that needs KS3's verification in place first, and on its own it fixes nothing a user
would notice. A3's contribution is the measurement: **four duplicated capabilities, thirteen
implementations, one capability with a single implementation as the control — and every disagreement
between copies is already logged as a defect.**
---

## 4. Wouter's hypothesis (charter observation 10), tested

> *"I just want two skills … one US-standard and one UK-standard. **Probably only SKILL.md will be
> different.**"*

### 4.1 What actually diverges

**[M]** 176 of 198 files differ; **22 are byte-identical**, and only **15 of 154** sub-lexicons are among them. Whole-tree changed lines **1,702 UK + 1,891 US =
3,593** — the charter's *"~3,600 lines"*. Within that, `scripts/` alone is **139 + 281 = 420** — the
charter's *"420 changed lines across 15 scripts"*. **Both charter figures reproduce exactly.**

| directory | differing files | UK lines | US lines |
|---|---|---|---|
| `SKILL.md` | 1 | 44 | 46 |
| `skill-docs/` | 6 of 8 | 75 | 114 |
| `references/` | 15 of 15 | 262 | 266 |
| `scripts/` | 15 of 20 | 139 | 281 |
| `sub-lexicons/` | 139 of 154 | 1,182 | 1,184 |

A **deliberately crude** fold of the known variant layer (spelling families, Clause/Section,
licence/license, indemnity/indemnification and ~35 doublets) accounts for **68.3%** of the 1,947 changed
line-pairs mechanically; **618 pairs in 93 files** it does not. *The fold is a filter, not a verdict — it
is tuned to under-explain, so a residue does not by itself mean a line is outside the variant layer.* The
residue was then read by file, heaviest first: `post_process` 132, `quality_check` 62, `04-translate` 50,
`general-legal` 37, `lexicon_compliance` 33, `SKILL.md` 31 — **345 of the 618 (56%) in six files** — plus
the remaining nine differing scripts in full. **[M for the counts; the classification below is my reading
of those lines, not a mechanical result.]**

### 4.2 Verdict, per category

**`SKILL.md` — the hypothesis is confirmed, and the divergence is load-bearing.** 31 of its 49 changed
line-pairs are the variant-selection logic itself: the `name:` field, the "do NOT ask the user" section,
which indicator to search the user's prompt for, which `--variant` default to pass, and the switch
semantics in both directions **[M]**. This is exactly the deliberate anti-drift hardcoding the charter's
counter-argument describes.

**`scripts/` — the hypothesis is directionally right and currently FALSE, which is the important result.**
An AST-equivalence test (which ignores comments entirely) over all 15 differing scripts **[M]**:

| what differs | scripts |
|---|---|
| **comments and docstrings only** (AST identical after docstring-stripping) | `extract_paragraphs`, `reorder_definitions`, `source_language_markers`, `translate_comments`, `translate_headers_footers`, `validate_reject_all`, `validate_segment_shapes` — **7** |
| **a `--variant` default value + help text** (legitimately variant-bearing, one line) | `verify_diligence` (+ the defaults inside `post_process`, `quality_check`) |
| **user-facing message strings only** | `apply_translations_textmatch` (2), `coalesce_fragmented_tcs` (2), `strip_noop_tracked_changes` (5), `validate_apply` (5) |
| **executable rule tables and a function signature** | `post_process`, `quality_check`, `lexicon_compliance` — **3** |

The last row is the finding, and it is one-directional — **the UK tree is the degraded one** **[M]**:

- `post_process.py`: `UK_SPELLING` **37 rules (UK tree) vs 60 (US tree)**; `US_SPELLING` **34 vs 91**. The
  UK package — the **default** variant, the one most users install — runs the *smaller* table in both
  directions. The 23 missing US→UK rules are the rev45b long-tail doublets: `plough` appears **17 times in
  the US tree and 0 times in the UK tree**.
- `post_process.py`: `fix_article_to_clause(root)` in the UK tree takes **no variant argument and
  hardcodes "Clause"**; in the US tree it is `fix_article_to_clause(root, variant='us')` and honours both.
  **Consequence: a UK-package user who follows SKILL.md's own documented US-English switch gets `--variant
  us` spelling and UK cross-references.** This is a **fourth U1 instance, the first in executable logic, and
  the first reachable through the skill's own instructions** **[M]** — see new finding N1.
- `lexicon_compliance.py`: a BLOCK regex reads `\bapplicant organisation:\s*$` in the UK tree and
  `\bapplicant organi[sz]ation:\s*$` in the US tree. **The UK gate cannot see the US spelling of the same
  calque** **[M]**.

**`strip_noop_tracked_changes.py` also shows the conversion reached identifiers**, not just prose:
`normalised` → `normalized`, `neighbour` → `neighbor` as **local variable names** **[M]**. Harmless to run,
corrosive to maintain — no diff between the trees can ever be clean.

**`references/` and `sub-lexicons/` — the hypothesis is right in principle and the current divergence is
worse than the charter records.**

Marker counts **[M]**:

| marker | UK sub-lex | US sub-lex | UK refs | US refs |
|---|---|---|---|---|
| `(US default)` | **0** | 25 | **0** | 16 |
| `(UK)` | 318 | 387 | 47 | 50 |
| `(US)` | 298 | 362 | 42 | 30 |

Two corrections to charter observation 8 follow. **(a)** Its own three sub-lexicon figures sum to a
shortfall of **158**, not "roughly 130"; including `references/` the totals are **UK 705 vs US 870, a
delta of 165**. **(b)** Its claim that the dual-variant design *"holds in `references/` but has eroded in
`sub-lexicons/`"* is **falsified** — `references/` has 16 `(US default)` markers in the US tree and 0 in
the UK tree, and the `(US)` marker count actually runs the *other* way (42 UK vs 30 US).

**And the cost of convergence is higher than a merge, because the two trees carry different substantive
advice.** In `references/general-legal.md` alone **[M]**:

- the *"shall vs will/must"* guidance is a **different paragraph** in each tree — the US one is longer,
  cites Bryan Garner and federal-court style guides, and concludes "default to *shall* — it reads correctly
  in both"; the UK one concludes "default to *shall* for UK and *will*/*must* for US". These are not
  mirror images; they are different advice.
- the UK spelling table's US column reads `practice (noun)` where the US table reads `practise (verb)` —
  the UK tree has **lost the noun/verb distinction** that `variant-conformance.md` calls the single
  most-missed pair.
- the UK row `| Schedule | Exhibit |` asserts that the US equivalent of *Schedule* is *Exhibit*; the US row
  reads `| Exhibit / Schedule | Schedule |`. Different mappings, not mirrored ones.
- the *amendment / modification* row is a free choice in the US tree and a UK-default instruction in the UK
  tree.

### 4.3 The decisive datum, and A3's verdict

Criterion 15 scored **10 on all twelve graded runs**, in both directions, including the hardest calls —
which reads as evidence that hardcoding protects. **U1's third instance refutes that reading**: a US
deliverable shipped `CLAUSES` as its operative-part heading while all 21 internal references read
`Section`, because a Spanish sub-lexicon row **in the US package** hardcoded the UK form with no marker,
contradicting `general-legal.md` in that same package.

**The review's reading holds, and A3 adds a fourth instance in code.** Hardcoding did not protect; it is
the *thing that failed*. What would have protected is a dual-variant row with explicit markers on both
sides — which is exactly what convergence requires anyway. And the parity check planned for branch 3 must
therefore cover **script string literals and function signatures**, not only lexicon rows.

**So, per category, and this is A3's answer to observation 10:**

| category | is the divergence load-bearing? | evidence |
|---|---|---|
| `SKILL.md` | **YES, genuinely** | 31 of 49 changed pairs are the variant-selection logic |
| `scripts/` | **NO — except one default flag value per script** | 7 of 15 differ only in comments; the 3 that differ in logic are drift, one-directional, with the default tree degraded |
| `references/` + `sub-lexicons/` | **NO, if every row carries both terms with markers** — but converging them is an editorial adjudication, not a merge | 165 missing markers; four measured cases of divergent *advice* in one file |
| gloss prose, Python comments, identifiers | **NO** | AST-identical after docstring stripping on 7 scripts |

**One thing the hypothesis did not anticipate, and it is the strongest argument for converging: the drift
is not only in the variant layer. `SKILL.md` in the UK tree carries a content error the US tree does not.**
Lines 326–327 of the UK file read *"do not anglicise them to US equivalents … and do not Americanise them
to UK equivalents"* — **the verbs are swapped**. The US file reads them the right way round **[M]**. A
blanket UK→US spelling conversion would have produced *"Anglicize … to US"*, so the US tree was
hand-corrected and the UK tree never received the correction. **A semantic error, in the always-loaded
file, in the variant section, in the default variant.**

### 4.4 The 20.2 classification — every divergence given one class, 2026-12-09 *(hop LT - 20.1/20.2, main `7e52410`)*

**A dated addition, not a revision of 4.1–4.3.** `tools/classify_drift.py` gives each of the parity check's 493 baselined items and each of the 1919 changed line-pairs (section 3.20's text measure, not 4.1's fold) one of five classes — *permitted variant layer · missing marker · one tree behind · substance · cannot classify*; the last two go to Wouter at 20.3 and are never folded. **The fold is the package's own** (each tree's UK-vs-US table and spelling tables), **then an orthographic fold counted apart**, as it is ours; **the fold's own sources are never read through it** — without that rule the UK tree's *Schedule → Exhibit* row, 4.2's finding, read as the variant layer. Its tests are `tests/test_classify_drift.py`; its counts below are re-derivable by running it.

**CORRECTED THE SAME DAY** *(the follow-up to #219)*: the first version's orthographic fold missed three UK/US spellings — *-isational*, *artefact*, *trade mark* — found when the escalated list was grouped by the words that differ, 29 line-pairs of plain spelling escalated. An audit that looks only for FALSE merges cannot see a MISS; grouping what was escalated by its words can. Its review added one more: a table cell giving both forms now equals one giving either once folded (34 line-pairs re-classed, 32 of them to missing marker). The figures below are the corrected run's.

| parity items, by kind | n | classes |
| --- | --- | --- |
| body-differs | 10 | one tree behind 10 |
| dictionary-row-count | 1 | one tree behind 1 |
| dictionary-row-missing | 215 | permitted variant layer 168 · one tree behind 28 · substance 16 · cannot classify 3 |
| rule-table-length | 4 | one tree behind 4 |
| signature | 1 | one tree behind 1 |
| single-variant-row | 262 | missing marker 262 |
| **all** | **493** | permitted variant layer 168 · missing marker 262 · one tree behind 44 · substance 16 · cannot classify 3 |

| changed line-pairs, by folder | n | classes |
| --- | --- | --- |
| `SKILL.md` | 47 | permitted variant layer 37 · missing marker 1 · one tree behind 3 · substance 5 · cannot classify 1 |
| `references` | 268 | permitted variant layer 209 · missing marker 4 · one tree behind 25 · substance 20 · cannot classify 10 |
| `scripts` | 304 | permitted variant layer 102 · missing marker 3 · one tree behind 166 · substance 20 · cannot classify 13 |
| `skill-docs` | 109 | permitted variant layer 62 · one tree behind 38 · substance 6 · cannot classify 3 |
| `sub-lexicons` | 1191 | permitted variant layer 1050 · missing marker 44 · one tree behind 74 · substance 12 · cannot classify 11 |
| **all** | **1919** | permitted variant layer 1460 · missing marker 52 · one tree behind 306 · substance 63 · cannot classify 38 |

**How the variant layer's 1460 were explained:** the package's own tables 837, the orthographic fold 615 (145 distinct word pairs, listed below), the UK-vs-US table's column order 8. **One tree behind's 306:** a line in one tree only 192, punctuation or markup only 6, words added in one tree 108.

**The 145 word pairs the orthographic fold equated, each with its count of line-pairs** — every one a spelling variant, none a change of word:

alphabetised / alphabetized 1; americanising / americanizing 1; amortisation / amortization 14; analogue / analog 2; analysing / analyzing 1; anglicising / anglicizing 1; artefact / artifact 2; artefacts / artifacts 3; artificialisation / artificialization 1; authorisations / authorizations 12; authorises / authorizes 10; authorising / authorizing 7; behaviour / behavior 17; capitalisation / capitalization 24; capitalise / capitalize 1; capitalised / capitalized 13; capitalises / capitalizes 1; capitalising / capitalizing 1; catalogue / catalog 6; categorisation / categorization 4; categorised / categorized 2; centralised / centralized 8; centres / centers 1; characterisation / characterization 4; collateralised / collateralized 1; consularisation / consularization 1; criminalise / criminalize 2; criminalises / criminalizes 1; criminalising / criminalizing 1; crystallisation / crystallization 2; crystallise / crystallize 1; customisation / customization 1; decarbonisation / decarbonization 1; defences / defenses 5; dematerialisation / dematerialization 1; dematerialised / dematerialized 2; dialogue / dialog 16; digitisation / digitization 2; disfavour / disfavor 1; endeavours / endeavors 1; equalisation / equalization 1; favouring / favoring 2; favours / favors 1; finalised / finalized 2; formalised / formalized 3; harbour / harbor 14; harmonisation / harmonization 2; harmonise / harmonize 2; harmonised / harmonized 10; immobilisation / immobilization 1; individualised / individualized 1; initialling / initialing 2; instalment / installment 17; instalments / installments 2; institutionalised / institutionalized 3; itemised / itemized 1; labelled / labeled 1; labelling / labeling 8; legalisation / legalization 31; legalised / legalized 1; liberalisation / liberalization 1; liberalised / liberalized 4; licences / licenses 16; localisation / localization 5; maximising / maximizing 1; metre / meter 2; metres / meters 1; minimise / minimize 1; minimising / minimizing 1; misdemeanour / misdemeanor 8; modelled / modeled 3; modelling / modeling 1; modernisation / modernization 3; modernised / modernized 6; modernises / modernizes 1; neighbour / neighbor 11; neighbouring / neighboring 9; neighbours / neighbors 1; normalisation / normalization 7; normalise / normalize 1; normalised / normalized 9; normalises / normalizes 2; notarisation / notarization 6; notarised / notarized 11; offences / offenses 40; operationalises / operationalizes 1; organisational / organizational 20; organisations / organizations 2; organises / organizes 1; parallelisation / parallelization 2; penalised / penalized 2; periodisation / periodization 1; prioritised / prioritized 1; prioritising / prioritizing 1; privatised / privatized 3; programmes / programs 4; rationalisation / rationalization 2; rationalise / rationalize 1; rationalising / rationalizing 1; realisation / realization 3; realise / realize 1; realised / realized 1; realising / realizing 1; recapitalisation / recapitalization 1; recharacterise / recharacterize 1; recognises / recognizes 2; recognising / recognizing 2; regularisation / regularization 2; reorganisation / reorganization 36; reorganisations / reorganizations 15; revitalisation / revitalization 1; romanisation / romanization 1; scrutinise / scrutinize 1; scrutinised / scrutinized 2; securitisation / securitization 3; securitised / securitized 1; serialisation / serialization 2; serialises / serializes 2; serialising / serializing 1; signalling / signaling 1; skilful / skillful 1; specialised / specialized 21; stabilisation / stabilization 1; standardisation / standardization 2; standardise / standardize 2; standardised / standardized 15; subsidised / subsidized 3; subsidises / subsidizes 1; summarisation / summarization 2; summarise / summarize 2; tokenisation / tokenization 3; tokenisations / tokenizations 1; tokenise / tokenize 6; tokeniser / tokenizer 1; tokenises / tokenizes 2; tokenising / tokenizing 6; trade mark / trademark 6; unauthorised / unauthorized 4; unrealised / unrealized 3; urbanisation / urbanization 6; utilisable / utilizable 1; utilising / utilizing 1; virtualised / virtualized 1; wilful / willful 12; wilfully / willfully 1

**THE NUMBER 7c WAITS ON: 459 of 1919 changed line-pairs the variant layer does not explain** — 101 escalated, the rest one tree behind or a missing marker. Not comparable with 4.1's 618 of 1,947, which came from A3's own fold over the rev44 archives.

**Escalated to 20.3:** 19 parity items — a row two trees hold differently is usually listed from each tree's side — and 101 line-pairs, located below by line, *uk/us*, at `7e52410` (*None*: the line is in one tree only). The parity rows:

- *substance* — `references/corporate-ma-jv.md::closing (US default) / completion (UK)`
- *substance* — `references/corporate-ma-jv.md::completion (UK) / closing (US)`
- *substance* — `references/general-legal.md::Exhibit / Schedule`
- *substance* — `references/general-legal.md::Schedule`
- *substance* — `references/general-legal.md::amendment`
- *substance* — `references/general-legal.md::amendment (UK) / modification (US)`
- *substance* — `references/general-legal.md::amendment (also "modification")`
- *substance* — `references/general-legal.md::amendment / modification`
- *substance* — `references/general-legal.md::defence, licence (noun), practice (noun)`
- *substance* — `references/general-legal.md::defense, license (noun), practice (noun)`
- *cannot classify* — `references/ip-it-technology.md::LICENCE GRANT`
- *cannot classify* — `references/ip-it-technology.md::LICENSE GRANT`
- *substance* — `references/ip-it-technology.md::licence agreement (UK) / license agreement (US)`
- *substance* — `references/ip-it-technology.md::license agreement (US default) / licence agreeme`
- *substance* — `references/ip-it-technology.md::software licence agreement (UK) / software licen`
- *substance* — `references/ip-it-technology.md::software license agreement (US default) / softwa`
- *cannot classify* — `references/ip-it-technology.md::sublicense (US default) / sub-licence (UK)`
- *substance* — `references/ip-it-technology.md::trade mark (UK) / trademark (US)`
- *substance* — `references/ip-it-technology.md::trademark (US default) / trade mark (UK)`

| file | substance, uk/us | cannot classify, uk/us |
| --- | --- | --- |
| `SKILL.md` | 183/183, 365/365, 366/366, 463/463, 474/475 | 464/464 |
| `references/corporate-ma-jv.md` | 32/32 | 536/536, 602/602 |
| `references/employment.md` | 121/121 | - |
| `references/finance-banking.md` | 329/329 | - |
| `references/general-legal.md` | 71/71, 72/72, 85/85, 178/178, 179/179, 236/239, 237/240, 247/250 | 180/180, 181/181, 182/182, 183/183, 238/241, 249/252, 251/254 |
| `references/ip-it-technology.md` | 48/48, 101/101, 105/105, 163/163, 191/191, 243/243, 337/337 | - |
| `references/litigation-settlement.md` | - | 219/219 |
| `references/taxes.md` | 460/460 | - |
| `references/transport-and-insurance.md` | 137/137 | - |
| `scripts/lexicon_compliance.py` | 194/194, 195/195, 199/200, 201/202, 202/203, 207/209, 210/212, 240/242, 268/270, 278/280, 317/319, 427/429 | 200/201, 203/204 |
| `scripts/post_process.py` | 10/10, 1540/1570, 1593/1686, 1643/1735, 1715/1816, 1716/1817 | 9/9, 793/793, 1552/1583, 1553/1584, 1554/1585, 1644/1736, 1645/1737, 1717/1818 |
| `scripts/quality_check.py` | 583/596, 593/609 | 14/14, 594/610, 595/611 |
| `skill-docs/03-lexicons-and-segments.md` | 226/227 | - |
| `skill-docs/04-translate.md` | 64/64, 83/83, 84/84 | - |
| `skill-docs/04b-translate-gates.md` | - | 71/71, 72/72, 73/73 |
| `skill-docs/06-postprocess-and-reorder.md` | 16/16, 133/132 | - |
| `sub-lexicons/french-corporate-ma-jv.md` | - | 371/371 |
| `sub-lexicons/french-ip-it-technology.md` | 101/101, 230/230 | 231/231, 232/232 |
| `sub-lexicons/french-permitting-environmental.md` | 272/272 | 273/273 |
| `sub-lexicons/german-corporate-ma-jv.md` | - | 376/376, 432/432, 433/433 |
| `sub-lexicons/german-employment.md` | 73/73 | - |
| `sub-lexicons/german-ip-it-technology.md` | 98/98, 228/228 | - |
| `sub-lexicons/italian-corporate-ma-jv.md` | - | 423/423 |
| `sub-lexicons/italian-general-legal.md` | - | 172/172 |
| `sub-lexicons/italian-ip-it-technology.md` | 174/174, 178/178, 347/347 | - |
| `sub-lexicons/portuguese-ip-it-technology.md` | 113/113 | - |
| `sub-lexicons/spanish-corporate-ma-jv.md` | - | 367/367 |
| `sub-lexicons/spanish-ip-it-technology.md` | 102/102 | 231/231 |
| `sub-lexicons/spanish-taxes.md` | 385/385 | - |

**A3's four named cases all land escalated:** F34 at `SKILL.md` 365/365 and 366/366; C21 in `scripts/lexicon_compliance.py` 194–203; the lost *practise (verb)* at `references/general-legal.md` 247/250 and the *Schedule → Exhibit* row at 249/252. U1's eight hardcoded renderings are the same in both trees, so no cross-tree class can see them; its parity item (the signature) is one tree behind, 20.4's and 20.5's.

### 4.5 The 20.3 rulings record — every escalated item and the decision that settles it, 2026-12-09 *(hop LT - 20.3, main `d45cf87`)*

**A dated addition.** 4.4's escalated population re-derived from main by `tools/classify_drift.py` — **19 parity items and 101 line-pairs, unchanged**, the trees untouched since `7e52410` — and every item given the one question of `temp/s1209-questions.md` that settles it: **87 of 87** outside `scripts/`, by a read-only coverage check whose planted control (one group's decision withdrawn) failed at 86 of 87. **The 33 script lines are 20.4's, by one program text and the probe** (Wouter's Q5); Q10's two defects, C21 and U1, live in those scripts and are 20.5's. **RULED** is Wouter's answer of the ~13:30 round (`DECISIONS-LOG.md`, 2026-12-09); **ASSUMED** is the recommended answer taken so the work does not stop, awaiting his ruling — nothing is applied at 20.3, so an assumption is reversed by a different answer before 20.5–20.7 edit the rows. The rows group the lines as `temp/s1209h_map.py` does (generated by it; line numbers *uk/us*).

| decision | what the recommended answer does |
| --- | --- |
| Q7 | the UK copy's two verbs the US copy's way round — "do not Americanise them to US … do not Anglicise them to UK" (F34) |
| Q8 | one complete row in both: UK "defence, licence (noun) / license (verb), practice (noun) / practise (verb)", US "defense, license (noun and verb), practice (noun and verb)" |
| Q9 | UK "Schedule" ↔ US "Exhibit / Schedule" in both |
| Q22 | every lexicon line says what both `SKILL.md` files say — the copy's own default, switched only by an explicit instruction, never inferred from governing law, audience or jurisdiction; *completion* keyed to UK, *closing* to US |
| Q23 | internal cross-references: "Clause" under UK, "Section" under US, in both copies, never "Article" |
| Q24 | Q8's rule carried into the IP and finance lexicons — licence/license, trade mark/trademark, sub-licence/sublicense — each line the whole rule, the copy's own default first |
| Q25 | the US copy's *shall* paragraph in both — "shall" the default for both variants, "will"/"must" only on an explicit plain-English request |
| Q26 | the US copy's *amendment / modification* row in both, and the word-table row dropped from the UK/US differences |
| Q27 | kept as each copy has it — the variant layer itself — and taught to the parity check as a permitted difference with its reason (Q3 of 2026-12-04) |
| Q28 | the fuller entry brought into the other copy in its own spelling; the US copy's mixed *authorised signatory / authorized representative* corrected |
| Q29 | "the withholding is applied" in both (the UK copy's "practised" a calque) |

| decision | status | parity items | lines, uk/us at `d45cf87` |
| --- | --- | --- | --- |
| Q7 | RULED | 0 | 2: `SKILL.md` 366/366; `SKILL.md` 365/365 |
| Q8 | RULED | 2 | 1: `references/general-legal.md` 247/250 |
| Q9 | RULED | 2 | 1: `references/general-legal.md` 249/252 |
| Q22 | ASSUMED | 2 | 11: `sub-lexicons/french-corporate-ma-jv.md` 371/371; `sub-lexicons/german-corporate-ma-jv.md` 376/376; `sub-lexicons/italian-corporate-ma-jv.md` 423/423; `sub-lexicons/spanish-corporate-ma-jv.md` 367/367; `references/general-legal.md` 238/241; `references/corporate-ma-jv.md` 536/536; `references/general-legal.md` 236/239; `references/general-legal.md` 237/240; `references/general-legal.md` 72/72; `references/corporate-ma-jv.md` 32/32; `references/general-legal.md` 71/71 |
| Q23 | ASSUMED | 0 | 11: `skill-docs/04b-translate-gates.md` 73/73; `skill-docs/04-translate.md` 83/83; `skill-docs/04b-translate-gates.md` 72/72; `sub-lexicons/italian-general-legal.md` 172/172; `SKILL.md` 463/463; `skill-docs/03-lexicons-and-segments.md` 226/227; `SKILL.md` 464/464; `SKILL.md` 474/475; `skill-docs/04b-translate-gates.md` 71/71; `skill-docs/04-translate.md` 84/84; `SKILL.md` 183/183 |
| Q24 | ASSUMED | 9 | 20: `sub-lexicons/french-ip-it-technology.md` 101/101; `sub-lexicons/german-ip-it-technology.md` 98/98; `sub-lexicons/portuguese-ip-it-technology.md` 113/113; `sub-lexicons/spanish-ip-it-technology.md` 102/102; `references/ip-it-technology.md` 163/163; `references/ip-it-technology.md` 337/337; `references/ip-it-technology.md` 101/101; `references/ip-it-technology.md` 191/191; `sub-lexicons/spanish-ip-it-technology.md` 231/231; `references/finance-banking.md` 329/329; `sub-lexicons/italian-ip-it-technology.md` 178/178; `sub-lexicons/french-ip-it-technology.md` 231/231; `sub-lexicons/german-ip-it-technology.md` 228/228; `sub-lexicons/french-ip-it-technology.md` 230/230; `references/ip-it-technology.md` 243/243; `sub-lexicons/french-ip-it-technology.md` 232/232; `sub-lexicons/italian-ip-it-technology.md` 347/347; `sub-lexicons/italian-ip-it-technology.md` 174/174; `references/ip-it-technology.md` 105/105; `references/ip-it-technology.md` 48/48 |
| Q25 | ASSUMED | 0 | 6: `references/general-legal.md` 181/181; `references/general-legal.md` 183/183; `references/general-legal.md` 182/182; `references/general-legal.md` 180/180; `references/general-legal.md` 179/179; `references/general-legal.md` 178/178 |
| Q26 | ASSUMED | 4 | 2: `references/general-legal.md` 251/254; `references/general-legal.md` 85/85 |
| Q27 | ASSUMED | 0 | 5: `skill-docs/04-translate.md` 64/64; `skill-docs/06-postprocess-and-reorder.md` 133/132; `sub-lexicons/french-permitting-environmental.md` 273/273; `skill-docs/06-postprocess-and-reorder.md` 16/16; `sub-lexicons/french-permitting-environmental.md` 272/272 |
| Q28 | ASSUMED | 0 | 8: `references/corporate-ma-jv.md` 602/602; `sub-lexicons/german-corporate-ma-jv.md` 433/433; `sub-lexicons/german-corporate-ma-jv.md` 432/432; `references/litigation-settlement.md` 219/219; `sub-lexicons/german-employment.md` 73/73; `references/transport-and-insurance.md` 137/137; `references/taxes.md` 460/460; `references/employment.md` 121/121 |
| Q29 | ASSUMED | 0 | 1: `sub-lexicons/spanish-taxes.md` 385/385 |


### 4.6 The 20.6 journal — every reference row changed, 2026-12-11 *(hop LT - 20.6, from main `5e4e621`)*

**A dated addition.** Sub-step 20.6 reconciled the two copies' fifteen reference dictionaries: **69 edits in
20 files — 50 in the UK copy, 19 in the US copy** — each copy edited on its own, in its own
spelling, every edit asserted to occur exactly once before anything was written. Each row names its ruling (Q8, Q9,
Q22–Q26 and Q28 of 2026-12-09, `DECISIONS-LOG.md` 2026-12-09 and 2026-12-11) or the class repair Wouter approved as a
class (Q4 of 2026-12-09: *missing marker* and *one tree behind* repaired in bulk, journalled). The three judgements
this hop took are Q10–Q12 of hop LT - 20.6 in `temp/s1211-questions.md`, each the recommended option: two rows that
name one form by design (the ISDA Schedule, FIDIC's Programme) taught to the parity check rather than edited; the
parity check's three changes; the small edits the class repair needed. In a cell below, `|` is written `¦` and a
line break `⏎`.

**What the parity check reports, before and after** *(`tools/parity_check.py`)*: the references' items **193 → 0** —
187 rows missing by their exact first cell, 1 row count, 5 single-form rows. Most of the 187 were one row written in
each copy's own spelling; after the edits the check pairs **192 reference first cells and 28 sub-lexicon ones** (each
copy's counted) as the variant layer by the WHOLE row (Q3 of 2026-12-04, Q3 of 2026-12-09); the rest were edited. Reading a reference's FIRST column — its English, where the arm had read the meaning column —
retired the 5 single-form flags (each on meaning or Avoid text) and found **21 real single-form rows**, repaired here
or, for the two named in Q10, taught by design. The baseline `tests/baselines/known-divergences.json`: **478 → 245**,
all 245 single-form rows in the sub-lexicons, 20.7's — 13 left it because Q26 took *amendment/modification* out of
the UK/US pairs, and 1 entered it (Q13). Model-read size of the references: UK 450,811 → 453,378 bytes, US 453,118 →
453,302.

| # | copy | file | why | before | after |
| --- | --- | --- | --- | --- | --- |
| 1 | uk | `general-legal.md` | Q22 - the copy's own default first, switched only on request | When the user requests US English output, use "efforts" throughout. When the user requests ⏎ UK English output, still default to "efforts" but note that "endeavours" is the traditional ⏎ UK alternative. The documents produced | In UK English output (the default), still default to "efforts" but note that "endeavours" is ⏎ the traditional UK alternative. In US English output (on request), use "efforts" throughout. ⏎ The documents produced |
| 2 | uk | `general-legal.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - the heading is standard in both variants, as the US copy says | ¦ miscellaneous ¦ Preferred heading for general/boilerplate provisions (UK). "General | ¦ miscellaneous ¦ Preferred heading for general/boilerplate provisions. "General |
| 3 | uk | `general-legal.md` | Q26 - the US copy's row in both | ¦ amendment (UK) / modification (US) ¦ Changes to the agreement. Default to "amendment" for UK-style drafting. ¦ — ¦ | ¦ amendment / modification ¦ Changes to the agreement. Both are acceptable; "amendment" is the more common term in both UK and US legal English. Default to "amendment" unless the document context calls for "modification". ¦ — ¦ |
| 4 | uk | `general-legal.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | ¦ indemnity (UK) / indemnification (US) ¦ An obligation to compensate for loss. Default to "indemnity" for UK drafting. ¦ — ¦ | ¦ indemnity (UK default) / indemnification (US) ¦ An obligation to compensate for loss. Default to "indemnity" for UK drafting; "indemnification" for US drafting. ¦ — ¦ |
| 5 | us | `general-legal.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | ¦ indemnification / indemnity ¦ An obligation to compensate for loss. Default to "indemnification" for US drafting; "indemnity" for UK drafting. ¦ — ¦ | ¦ indemnification (US default) / indemnity (UK) ¦ An obligation to compensate for loss. Default to "indemnification" for US drafting; "indemnity" for UK drafting. ¦ — ¦ |
| 6 | us | `general-legal.md` | Q28 - the fuller entry brought up | ¦ undertakings (UK finance) / covenants (M&A/US) / | ¦ undertakings (UK finance/LMA) / covenants (M&A/US) / |
| 7 | uk | `general-legal.md` | Q25 - the US copy's text in both | - **"Shall" vs "will" / "must"**: UK legal English traditionally uses "shall" for imposing ⏎   obligations ("the Borrower shall repay"). Modern plain-English drafting and some US ⏎   practice prefer "will" or "must". Match the drafting convention of the source document's ⏎   likely audience. If the source document is from a magic circle or top-tier City law firm ⏎   context, "shall" is expected. If the user has no preference, default to "shall" for UK ⏎   and "will" or "must" for US. | - **"Shall" vs "will" / "must"**: Traditional legal English uses "shall" for imposing ⏎   obligations ("the Borrower shall repay"); this is the norm in UK legal drafting and ⏎   remains the dominant convention in US legal drafting as well. Modern plain-English ⏎   drafting (Bryan Garner, federal-court style guides) prefers "will" or "must". Match the ⏎   drafting convention of the source document's likely audience. If the source document is ⏎   from a magic circle, top-tier City or top-tier Wall Street law firm context, "shall" is ⏎   expected. If the user has no preference, default to "shall" — it reads correctly in both ⏎   US and UK legal English. Reach for "will"/"must" only when the user has explicitly asked ⏎   for plain-English drafting. |
| 8 | uk | `general-legal.md` | Q22 - what SKILL.md says: an explicit instruction, never inferred | Default to **UK English** spelling and conventions for European legal documents. Use US ⏎ English only if the user specifies or the document context clearly requires it (e.g., ⏎ documents governed by US law). | Default to **UK English** spelling and conventions. Use US English only when the user ⏎ has explicitly asked for it in the original request; never infer it from the document's ⏎ governing law, audience or jurisdiction. |
| 9 | us | `general-legal.md` | Q22 - what SKILL.md says: an explicit instruction, never inferred | Default to **US English** spelling and conventions. Use UK English only if the user ⏎ specifies or the document context clearly requires it (e.g., documents governed by ⏎ English law or addressed to a UK-based audience). | Default to **US English** spelling and conventions. Use UK English only when the user ⏎ has explicitly asked for it in the original request; never infer it from the document's ⏎ governing law, audience or jurisdiction. |
| 10 | uk | `general-legal.md` | Q8 - one complete row in both | ¦ defence, licence (noun), practice (noun) ¦ defense, license (noun), practice (noun) ¦ | ¦ defence, licence (noun) / license (verb), practice (noun) / practise (verb) ¦ defense, license (noun and verb), practice (noun and verb) ¦ |
| 11 | us | `general-legal.md` | Q8 - one complete row in both | ¦ defense, license (noun), practice (noun) ¦ defence, licence (noun), practise (verb) ¦ | ¦ defense, license (noun and verb), practice (noun and verb) ¦ defence, licence (noun) / license (verb), practice (noun) / practise (verb) ¦ |
| 12 | uk | `general-legal.md` | Q9 - UK Schedule against US Exhibit / Schedule, in both | ¦ Schedule ¦ Exhibit ¦ | ¦ Schedule ¦ Exhibit / Schedule ¦ |
| 13 | uk | `general-legal.md` | Q26 - the modification pairing out of the UK/US differences | ¦ amendment ¦ modification ¦ | *(row deleted)* |
| 14 | us | `general-legal.md` | Q26 - the modification pairing out of the UK/US differences | ¦ amendment (also "modification") ¦ amendment ¦ | *(row deleted)* |
| 15 | uk | `general-legal.md` | Q23 - Clause under UK, Section under US, in both | `§ 5` becomes `Clause 5` (the cross-reference row above) | `§ 5` becomes `Clause 5` (UK default) / `Section 5` (US) (the cross-reference row above) |
| 16 | uk | `consumer-retail.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | ¦ catalogue ¦ Printed or digital document listing available products with descriptions/prices ¦ "catalog" (US spelling); "product list" (less formal) ¦ | ¦ catalogue (UK default) / catalog (US) ¦ Printed or digital document listing available products with descriptions/prices ¦ "product list" (less formal) ¦ |
| 17 | uk | `corporate-ma-jv.md` | Q22 - completion keyed to UK, closing to US, never to the transaction's place | ¦ completion (UK) / closing (US) ¦ The moment when the transaction is consummated ¦ Default to "completion" for European transactions ¦ | ¦ completion (UK default) / closing (US) ¦ The moment when the transaction is consummated ¦ Default to "completion" under UK English; "closing" under US English ¦ |
| 18 | uk | `corporate-ma-jv.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | (unanimous confirmation) | (unanimous confirmation; UK default. US: "favorable") |
| 19 | uk | `corporate-ma-jv.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | "duly authorised under [a] [special / general] power of attorney" | "duly authorised under [a] [special / general] power of attorney" (UK default; US: "authorized") |
| 20 | uk | `corporate-ma-jv.md` | Q22 - completion keyed to UK, closing to US; both forms marked | ¦ COMPLETION ¦ "CLOSING" (acceptable in US) ¦ | ¦ COMPLETION (UK default) / CLOSING (US) ¦ — ¦ |
| 21 | us | `corporate-ma-jv.md` | Q22 - completion keyed to UK, closing to US; both forms marked | ¦ COMPLETION ¦ "CLOSING" (acceptable in US) ¦ | ¦ CLOSING (US default) / COMPLETION (UK) ¦ — ¦ |
| 22 | uk | `corporate-ma-jv.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ INDEMNIFICATION ¦ — ¦ | ¦ INDEMNITY (UK default) / INDEMNIFICATION (US) ¦ — ¦ |
| 23 | us | `corporate-ma-jv.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ INDEMNIFICATION ¦ — ¦ | ¦ INDEMNIFICATION (US default) / INDEMNITY (UK) ¦ — ¦ |
| 24 | uk | `corporate-ma-jv.md` | Q22 - the US copy's rule, in the UK copy's variant | Default to UK for European transactions unless the document context indicates US style. | Default to UK English. Only switch to US on an explicit user instruction in the original prompt (e.g. 'use US English'); do NOT infer from governing law, audience, or jurisdiction. |
| 25 | uk | `corporate-ma-jv.md` | Q28 - the fuller entry brought up; the US copy's mixed authorised/authorized corrected | documents, "authorised signatory" or "authorised representative" may be more natural ⏎   depending on context. | documents, "authorised signatory" or "authorised representative" may be more natural ⏎   depending on context (UK default; under --variant us: "authorized signatory" / ⏎   "authorized representative"). |
| 26 | us | `corporate-ma-jv.md` | Q28 - the fuller entry brought up; the US copy's mixed authorised/authorized corrected | depending on context (US default; under --variant uk: "authorised signatory" / ⏎   "authorized representative"). | depending on context (US default; under --variant uk: "authorised signatory" / ⏎   "authorised representative"). |
| 27 | uk | `employment.md` | Q28 - the fuller entry brought up | ¦ trade union ¦ Formal organisation representing workers' interests in negotiations with employers ¦ "union" (informal); "labor union" (US term) ¦ | ¦ trade union ¦ Formal organisation representing workers' interests in negotiations with employers (UK: "trade union" is preferred; US: "labor union" is also standard and uses the spelling "organization") ¦ "union" (informal as primary term) ¦ |
| 28 | uk | `energy-infrastructure.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | ¦ indemnity / indemnification ¦ Party A agrees to compensate Party B for specified losses; common in energy PPAs. Default to "indemnity" for UK drafting; "indemnification" is the US variant. ¦ | ¦ indemnity / indemnification ¦ Party A agrees to compensate Party B for specified losses; common in energy PPAs. Default to "indemnity" for UK drafting (the skill default); "indemnification" is the US variant under --variant us. ¦ |
| 29 | uk | `finance-banking.md` | Q24 - licence/license whole, the copy's own default first | ¦ licence / authorisation (sanctions context) ¦ | ¦ licence (UK default) / license (US) / authorisation (sanctions context) ¦ |
| 30 | us | `finance-banking.md` | Q24 - licence/license whole, the copy's own default first | ¦ license / authorization (sanctions context) ¦ | ¦ license (US default) / licence (UK) / authorization (sanctions context) ¦ |
| 31 | uk | `finance-banking.md` | Q23 - Clause under UK, Section under US, never Article | - **"Article" vs "Clause"**: Use "Clause" for internal cross-references within the document. | - **"Article" vs "Clause" vs "Section"**: Use "Clause" (UK default / LMA tradition) or "Section" (US) for internal cross-references within the document. |
| 32 | uk | `finance-banking.md` | Q24 - the licence rule stated whole | - **UK vs US English**: This lexicon uses UK conventions by default (e.g., "recognised", "licence" as noun, "organisation", "utilisation"). US alternatives noted where material (e.g., "authorization" vs "authorisation"). | - **UK vs US English**: This lexicon uses UK conventions by default (e.g., "recognised", "licence" as noun and "license" as verb, "organisation", "utilisation"). US alternatives noted where material (e.g., UK "authorisation" vs US "authorization"). |
| 33 | us | `finance-banking.md` | Q24 - the licence rule stated whole | - **US vs UK English**: This lexicon uses US conventions by default (e.g., "recognized", "license", "organization", "utilization"). | - **US vs UK English**: This lexicon uses US conventions by default (e.g., "recognized", "license" as noun and verb, "organization", "utilization"). |
| 34 | uk | `ip-it-technology.md` | Q24 - trade mark/trademark whole, own default first | ¦ trade mark (UK) / trademark (US) ¦ Sign used to distinguish goods/services; "trade mark" (two words) is UK standard; default to UK spelling unless user requests US translation ¦ | ¦ trade mark (UK default) / trademark (US) ¦ Sign used to distinguish goods/services; "trademark" (one word) is US standard; "trade mark" (two words) is UK / EUIPO standard; default to UK under the skill's UK default, US under --variant us ¦ |
| 35 | uk | `ip-it-technology.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | ¦ genericisation / loss of distinctiveness ¦ Occurs when trade mark becomes common name for product category ¦ | ¦ genericisation / loss of distinctiveness ¦ Occurs when trade mark becomes common name for product category. UK default; US: "genericization". ¦ |
| 36 | uk | `ip-it-technology.md` | Q24 | ¦ licence agreement (UK) / license agreement (US) ¦ Contract granting permission to use IP (patent, trademark, copyright, know-how); default to UK spelling unless user requests US translation ¦ Licensing contract (imprecise); IP authorisation agreement ¦ | ¦ licence agreement (UK default) / license agreement (US) ¦ Contract granting permission to use IP (patent, trademark, copyright, know-how); default to UK spelling under the skill's UK default, US spelling under --variant us ¦ Licensing contract (imprecise); IP authorisation agreement ¦ |
| 37 | uk | `ip-it-technology.md` | Q24 | ¦ patent licence ¦ Specific licence permitting use of patented technology ¦ Patent license (US) ¦ | ¦ patent licence (UK default) / patent license (US) ¦ Specific licence permitting use of patented technology ¦ — ¦ |
| 38 | uk | `ip-it-technology.md` | Q24 | ¦ trade mark licence ¦ Licence permitting use of registered trade mark; licensor retains ownership ¦ Mark licence ¦ | ¦ trade mark licence (UK default) / trademark license (US) ¦ Licence permitting use of registered trade mark; licensor retains ownership ¦ Mark licence ¦ |
| 39 | uk | `ip-it-technology.md` | Q24 - and the row count: the US copy's two rows already share this key | ¦ sub-licence ¦ Licence granted by licensee to third party (requires licensor's permission unless permitted) ¦ Sublicense (one word, US) ¦ | ¦ sub-licence (UK default) / sublicense (US) ¦ Licence granted by licensee to third party (requires licensor's permission unless permitted) ¦ Second-tier licence ¦ |
| 40 | uk | `ip-it-technology.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | US uses "trademark" (one word). Default to UK primary with US alternative noted. | US English uses "trademark" (one word). Default to UK primary with US alternative noted. |
| 41 | uk | `ip-it-technology.md` | Q24 - the licence rule stated whole | UK: "licence" (noun) and "license" (verb); US: "license" for both. Default to UK noun form. | UK: "licence" (noun) and "license" (verb) (the default for this skill); US: "license" for both noun and verb. Default to UK "licence" (noun) and "license" (verb). |
| 42 | uk | `ip-it-technology.md` | Q24 | ¦ software licence agreement (UK) / software license agreement (US) ¦ Contract granting right to use software; default to UK spelling unless user requests US translation ¦ | ¦ software licence agreement (UK default) / software license agreement (US) ¦ Contract granting right to use software; default to UK spelling under the skill's UK default, US spelling under --variant us ¦ |
| 43 | uk | `ip-it-technology.md` | Q24 | ¦ perpetual licence ¦ Licence with no expiration date; distinguishes from term licence; US: "perpetual license" ¦ Forever licence ¦ | ¦ perpetual licence (UK default) / perpetual license (US) ¦ Licence with no expiration date; distinguishes from term licence ¦ Forever licence ¦ |
| 44 | uk | `ip-it-technology.md` | Q24 - the forms named in the term; the note names them by variant, so one row in both | ¦ sub-licence (UK) / sublicense (US) ¦ Licence granted by licensee to third party (typically requires licensor consent); default to hyphenated UK form unless user requests US ¦ Second-tier licence ¦ | ¦ sub-licence (UK default) / sublicense (US) ¦ Licence granted by licensee to third party (typically requires licensor consent); default to the UK form under the skill's UK default, the US form under --variant us ¦ Second-tier licence ¦ |
| 45 | us | `ip-it-technology.md` | Q24 - the forms named in the term; the note names them by variant, so one row in both | default to US "sublicense" (one word) under the skill's US default, UK "sub-licence" (hyphenated) under --variant uk ¦ | default to the US form under the skill's US default, the UK form under --variant uk ¦ |
| 46 | uk | `ip-it-technology.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - the GDPR's spelling stays in the meaning, where the US copy already gives it | ¦ anonymisation ¦ Irreversible process rendering data unable to identify individuals (GDPR concept) ¦ Anonymization (US); De-identification ¦ | ¦ anonymisation (UK default) / anonymization (US) ¦ Irreversible process rendering data unable to identify individuals (GDPR concept; the GDPR itself uses the UK spelling "anonymisation") ¦ De-identification (US legal term; technically distinct from GDPR-grade anonymisation) ¦ |
| 47 | us | `ip-it-technology.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - the GDPR's spelling stays in the meaning, where the US copy already gives it | ¦ anonymization (US default) / anonymisation (UK / GDPR text) ¦ | ¦ anonymization (US default) / anonymisation (UK) ¦ |
| 48 | uk | `ip-it-technology.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - as anonymisation | ¦ pseudonymisation ¦ Processing rendering data unidentifiable without additional information (GDPR concept) ¦ Pseudonymization (US); Tokenization (different) ¦ | ¦ pseudonymisation (UK default) / pseudonymization (US) ¦ Processing rendering data unidentifiable without additional information (GDPR concept; the GDPR itself uses the UK spelling "pseudonymisation") ¦ Tokenisation (different concept) ¦ |
| 49 | us | `ip-it-technology.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - as anonymisation | ¦ pseudonymization (US default) / pseudonymisation (UK / GDPR text) ¦ | ¦ pseudonymization (US default) / pseudonymisation (UK) ¦ |
| 50 | uk | `ip-it-technology.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | ¦ data centre (UK) / data center (US) ¦ Physical facility housing computing infrastructure; default to UK spelling ¦ | ¦ data centre (UK default) / data center (US) ¦ Physical facility housing computing infrastructure; default to UK spelling under the skill's UK default, US spelling under --variant us ¦ |
| 51 | uk | `ip-it-technology.md` | Q24 - the licence rule stated whole | UK: "licence" (noun) and "license" (verb); US: "license" for both. Default to UK noun form in legal lexicon. | UK: "licence" (noun) and "license" (verb) (the default for this skill); US: "license" for both noun and verb. Default to UK "licence" (noun) and "license" (verb) in legal lexicon. |
| 52 | uk | `ip-it-technology.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - the general-legal pairing; the Avoid list no longer forbids the other variant's form | ¦ indemnity (IP infringement) ¦ Developer's promise to protect customer from third-party IP infringement claims arising from developed software ¦ Infringement indemnity; IP indemnification ¦ | ¦ indemnity (UK default) / indemnification (US) ¦ Developer's promise to protect customer from third-party IP infringement claims arising from developed software (IP infringement) ¦ Infringement indemnity ¦ |
| 53 | us | `ip-it-technology.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - the general-legal pairing; the Avoid list no longer forbids the other variant's form | ¦ indemnity (IP infringement) ¦ Developer's promise to protect customer from third-party IP infringement claims arising from developed software ¦ Infringement indemnity; IP indemnification ¦ | ¦ indemnification (US default) / indemnity (UK) ¦ Developer's promise to protect customer from third-party IP infringement claims arising from developed software (IP infringement) ¦ Infringement indemnity ¦ |
| 54 | uk | `litigation-settlement.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | ¦ defence / objection ¦ | ¦ defence (UK default) / defense (US) / objection ¦ |
| 55 | us | `litigation-settlement.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | ¦ defense / objection ¦ | ¦ defense (US default) / defence (UK) / objection ¦ |
| 56 | uk | `litigation-settlement.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - the US copy led with the UK spelling | ¦ defence / statement of defence (UK) / answer (US) ¦ | ¦ defence (UK default) / defense (US) / statement of defence (UK) / answer (US) ¦ |
| 57 | us | `litigation-settlement.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - the US copy led with the UK spelling | ¦ defence / statement of defence (UK) / answer (US) ¦ | ¦ defense (US default) / defence (UK) / statement of defence (UK) / answer (US) ¦ |
| 58 | uk | `litigation-settlement.md` | Q28 - the fuller entry brought up | ¦ eminent domain (US — recognisable but keep UK default) ¦ | ¦ "expropriation" is the most internationally recognised English term and works under both UK and US variants. "Eminent domain" is the US-specific term (use under --variant us only when the source jurisdiction is the US). "Compulsory purchase" is the UK-specific term (use under --variant uk only when the source jurisdiction is the UK). ¦ |
| 59 | uk | `litigation-settlement.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - both forms in the term, where the fold cannot reach -isance | ¦ recognisance / undertaking ¦ Formal promise to appear, with or without sureties ¦ | ¦ recognisance (UK default) / recognizance (US) / undertaking ¦ Formal promise to appear, with or without sureties ¦ |
| 60 | us | `litigation-settlement.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - both forms in the term, where the fold cannot reach -isance | ¦ recognizance / undertaking ¦ Formal promise to appear, with or without sureties (US default; UK: "recognisance") ¦ | ¦ recognizance (US default) / recognisance (UK) / undertaking ¦ Formal promise to appear, with or without sureties ¦ |
| 61 | uk | `litigation-settlement.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | (e.g., fine, compliance programme) — UK/US concept ¦ | (e.g., fine, compliance programme) — UK/US concept (UK default; US: "compliance program") ¦ |
| 62 | uk | `permitting-environmental.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | free EU ETS allowances for these sectors (2026–2034). | free EU ETS allowances for these sectors (2026–2034). Under the UK default the skill renders these terms as "aluminium" / "fertilisers", the spellings of the EU regulation itself; under `--variant us` it renders them "aluminum" / "fertilizers", except when quoting the regulation text directly. |
| 63 | uk | `taxes.md` | Q28 - the fuller entry brought up | separator and the dot as thousands separator (1.234,56). UK English uses the ⏎   reverse (1,234.56). When translating tax figures, convert the format to UK ⏎   English style unless the user specifies otherwise. | separator and the dot as thousands separator (1.234,56). UK and US English both use ⏎   the reverse (1,234.56). When translating tax figures, convert the format to UK/US ⏎   English style (1,234.56) unless the user specifies otherwise. |
| 64 | uk | `trading-capital-markets.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | - **UK vs US English**: This lexicon uses UK English conventions (e.g., "recognised", "licence" as ⏎   noun). US alternatives noted where material (e.g., "authorization" vs "authorisation"). | - **UK vs US English**: This lexicon uses UK English conventions by default (e.g., "recognised", "licence" as ⏎   noun). US alternatives noted where material (e.g., UK "authorisation" vs US "authorization"). |
| 65 | uk | `transport-and-insurance.md` | Q28 - the fuller entry brought up | ¦ containerisation ¦ Placement of goods in standard containers for transport ¦ containerization (US spelling), containerized transport ¦ | ¦ containerisation (UK default) / containerization (US) ¦ Placement of goods in standard containers for transport ¦ containerised transport (use the noun form instead) ¦ |
| 66 | uk | `transport-and-insurance.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - the UK copy rendered the US form alone | ¦ indemnification ¦ Holding harmless; | ¦ indemnity (UK default) / indemnification (US) ¦ Holding harmless; |
| 67 | us | `transport-and-insurance.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) - the UK copy rendered the US form alone | ¦ indemnification ¦ Holding harmless; | ¦ indemnification (US default) / indemnity (UK) ¦ Holding harmless; |
| 68 | uk | `ndas-service-agreements.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | ¦ indemnity ¦ An obligation to compensate the other party for specified losses ¦ — ¦ | ¦ indemnity (UK default) / indemnification (US) ¦ An obligation to compensate the other party for specified losses ¦ — ¦ |
| 69 | us | `ndas-service-agreements.md` | class repair - missing marker / one tree behind (Q4 of 2026-12-09) | ¦ indemnity ¦ An obligation to compensate the other party for specified losses ¦ — ¦ | ¦ indemnification (US default) / indemnity (UK) ¦ An obligation to compensate the other party for specified losses ¦ — ¦ |

### 4.7 The 20.7 journal — every sub-lexicon row and ruled line changed, 2026-12-11 *(hop LT - 20.7, from main `8e9fc4b`)*

**A dated addition.** Sub-step 20.7 reconciled the two copies' sub-lexicons, and applied the rulings section 4.5 places
in them and Q23's three skill-doc lines: **281 edits in 154 files — 155 in the UK copy, 126 in the US copy; 255 rows
and 26 ruled lines** — each copy edited on its own, in its own spelling, every edit asserted to occur exactly once and
every rewritten cell re-read by the parity check's own reader before anything was written (`temp/s1211_207_patch.py`;
this table is its edit list). A row takes both forms, the copy's own first: *"indemnity (UK default) /
indemnification (US)"* in the UK copy, *"indemnification (US default) / indemnity (UK)"* in the US copy; a compound
whose marker sat on its head word alone is written out whole (*"distribution licence (UK default) / distribution
license (US)"*). **Seventeen rows in each copy render a variant-controlled word in a sense the variant choice does not
govern** — a statute's *Section* (nine rows), an insurer's *indemnity* (six), a timetable's *schedule*, an exhibit in
evidence (Q13 of hop LT - 20.6) — and say so in the row, *"(both variants)"*, which the parity check reads and prints
every run; filed as Q14 of hop LT - 20.7, the recommended option taken. In a cell below, `|` is written `¦` and a line
break `⏎`.

**What the parity check reports, before and after** *(`tools/parity_check.py`)*: within-tree single-form rows **245
→ 0**, and **8 → 0** that the corrected reader found — the old reader split a cell on `/` before dropping its
parentheses, so a gloss holding a slash, *"Schedule (US/UK)"*, cut the cell and the row was never read (six US Annex
rows rendering *Schedule* with no *Exhibit*, and the Italian *licenza (exclusive / non-exclusive)* row in each copy);
nested parentheses are now stripped innermost first. The baseline `tests/baselines/known-divergences.json`: **245 →
0**, empty. Model-read size: sub-lexicons UK 2,505,801 → 2,510,156 bytes, US 2,509,390 → 2,512,749; the three UK
skill docs 73,376 → 73,589, the US copy's unchanged.

| # | copy | file | why | before | after |
| --- | --- | --- | --- | --- | --- |
| 1 | uk | `french-corporate-ma-jv.md` | Q22 - the copy's own default, switched only by an explicit instruction, never inferred | Default to UK unless the document context or governing law indicates US style. | Default to UK English. Only switch to US on an explicit user instruction in the original prompt (e.g. 'use US English'); do NOT infer from governing law, audience, or jurisdiction. |
| 2 | uk | `german-corporate-ma-jv.md` | Q22 - the copy's own default, switched only by an explicit instruction, never inferred | Default to UK unless the document context or governing law indicates US style. | Default to UK English. Only switch to US on an explicit user instruction in the original prompt (e.g. 'use US English'); do NOT infer from governing law, audience, or jurisdiction. |
| 3 | uk | `italian-corporate-ma-jv.md` | Q22 - the copy's own default, switched only by an explicit instruction, never inferred | Default to UK unless the document context or governing law indicates US style. | Default to UK English. Only switch to US on an explicit user instruction in the original prompt (e.g. 'use US English'); do NOT infer from governing law, audience, or jurisdiction. |
| 4 | uk | `spanish-corporate-ma-jv.md` | Q22 - the copy's own default, switched only by an explicit instruction, never inferred | Default to UK unless the document context or governing law indicates US style. | Default to UK English. Only switch to US on an explicit user instruction in the original prompt (e.g. 'use US English'); do NOT infer from governing law, audience, or jurisdiction. |
| 5 | uk | `french-ip-it-technology.md` | Q24 - trade mark/trademark whole, the copy's own default first, switched by --variant, never by audience | Use "trade mark" (two words, UK) or "trademark" (one word, US) ⏎   depending on target audience. Default to UK (two words). | Use "trade mark" (two words, UK default) or "trademark" (one word, US) ⏎   under --variant us. Default to UK (two words). |
| 6 | us | `french-ip-it-technology.md` | Q24 - trade mark/trademark whole, the copy's own default first, switched by --variant, never by audience | Use "trade mark" (two words, UK) or "trademark" (one word, US) ⏎   depending on target audience. Default to US (one word: trademark). | Use "trademark" (one word, US default) or "trade mark" (two words, UK) ⏎   under --variant uk. Default to US (one word: trademark). |
| 7 | uk | `german-ip-it-technology.md` | Q24 - trade mark/trademark whole, the copy's own default first, switched by --variant, never by audience | Use "trade mark" (two words, UK) or "trademark" (one word, US) ⏎   depending on target audience. Default to UK (two words). | Use "trade mark" (two words, UK default) or "trademark" (one word, US) ⏎   under --variant us. Default to UK (two words). |
| 8 | us | `german-ip-it-technology.md` | Q24 - trade mark/trademark whole, the copy's own default first, switched by --variant, never by audience | Use "trade mark" (two words, UK) or "trademark" (one word, US) ⏎   depending on target audience. Default to US (one word: trademark). | Use "trademark" (one word, US default) or "trade mark" (two words, UK) ⏎   under --variant uk. Default to US (one word: trademark). |
| 9 | uk | `portuguese-ip-it-technology.md` | Q24 - trade mark/trademark whole, the copy's own default first, switched by --variant, never by audience | Use "trade mark" (two words, UK) or "trademark" (one word, US) ⏎   depending on target audience. Default to UK (two words). | Use "trade mark" (two words, UK default) or "trademark" (one word, US) ⏎   under --variant us. Default to UK (two words). |
| 10 | us | `portuguese-ip-it-technology.md` | Q24 - trade mark/trademark whole, the copy's own default first, switched by --variant, never by audience | Use "trade mark" (two words, UK) or "trademark" (one word, US) ⏎   depending on target audience. Default to US (one word: trademark). | Use "trademark" (one word, US default) or "trade mark" (two words, UK) ⏎   under --variant uk. Default to US (one word: trademark). |
| 11 | uk | `spanish-ip-it-technology.md` | Q24 - trade mark/trademark whole, the copy's own default first, switched by --variant, never by audience | Use "trade mark" (two words, UK) or "trademark" (one word, US) ⏎   depending on target audience. Default to UK (two words). | Use "trade mark" (two words, UK default) or "trademark" (one word, US) ⏎   under --variant us. Default to UK (two words). |
| 12 | us | `spanish-ip-it-technology.md` | Q24 - trade mark/trademark whole, the copy's own default first, switched by --variant, never by audience | Use "trade mark" (two words, UK) or "trademark" (one word, US) ⏎   depending on target audience. Default to US (one word: trademark). | Use "trademark" (one word, US default) or "trade mark" (two words, UK) ⏎   under --variant uk. Default to US (one word: trademark). |
| 13 | uk | `italian-ip-it-technology.md` | Q24 - trade mark/trademark whole, the copy's own default first, switched by --variant, never by audience; as the US copy's line | - **"Marchio" spelling**: Always "trade mark" (UK) or "trademark" (US) depending on target audience. Default to UK (two words). | - **"Marchio" spelling**: Always "trade mark" (UK, two words) by default; US form is "trademark" (one word), under --variant us. Default to UK. |
| 14 | uk | `french-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | US English uses "license" for both. Default ⏎   to UK noun form. | US English uses "license" for both noun and verb. Default ⏎   to UK "licence" (noun) and "license" (verb). |
| 15 | uk | `spanish-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | US English uses "license" for both. Default ⏎   to UK noun form. | US English uses "license" for both noun and verb. Default ⏎   to UK "licence" (noun) and "license" (verb). |
| 16 | uk | `german-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | (noun) / "license" (verb). US English uses "license" for both. Default to UK noun form. | (noun) / "license" (verb). US English uses "license" for both noun and verb. Default to UK "licence" (noun) and "license" (verb). |
| 17 | us | `spanish-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | Spanish uses "licencia" for both noun and verb. UK English uses ⏎   "licence" (noun) / "license" (verb). US English uses "license" for both. Default ⏎   to US "license" (single form covers both noun and verb in US). | Spanish uses "licencia" for both noun and verb. US English uses ⏎   "license" for both noun and verb (the default); UK English uses "licence" (noun) / ⏎   "license" (verb). Default to US "license" (single form covers both noun and verb in US). |
| 18 | us | `french-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | are written with -c-). UK English ⏎   uses "licence" (noun) / "license" (verb). US English uses "license" for both noun ⏎   and verb. Default to US "license" (single form covers both noun and verb in US). | are written with -c-). US English ⏎   uses "license" for both noun and verb (the default); UK English uses "licence" (noun) ⏎   / "license" (verb). Default to US "license" (single form covers both noun and verb in US). |
| 19 | uk | `italian-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first; as the US copy's line | always translates to UK "licence" (noun) or "license" (US). Default UK noun form. | always translates to UK "licence" (noun) / "license" (verb) (the default); US form is "license" (noun and verb). |
| 20 | uk | `italian-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first; as the US copy's line | English requires "licence" (UK noun), "license" (US noun/verb). Default to UK noun. | English uses "licence" (noun) / "license" (verb) (UK) by default; US form is "license" (noun and verb). |
| 21 | uk | `finnish-ip-it-technology.md` | Q24 - and the heading a blanket pass left as LICENSE / LICENSE, as every other IP sub-lexicon gives it (the UK copy's twin of the US row) | ¦ käyttöoikeus / lisenssi ¦ LICENCE / LICENSE ¦ | ¦ käyttöoikeus / lisenssi ¦ RIGHT OF USE / LICENCE (UK default) / LICENSE (US) ¦ |
| 22 | uk | `german-corporate-ma-jv.md` | Q28 - the fuller entry brought up | "enduring power of attorney" (UK) or "lasting power of attorney" (England/Wales after ⏎   2007). Do not translate as "advance directive" — that is a different instrument. | "enduring power of attorney" (UK default) / "lasting power of attorney" (England/Wales ⏎   after 2007) or "durable power of attorney" (US). Do not translate as "advance ⏎   directive" — that is a different instrument. |
| 23 | uk | `german-employment.md` | Q28 - the fuller entry brought up | ¦ Pflegezeit ¦ carer's leave / care leave ¦ | ¦ Pflegezeit ¦ carer's leave (UK default) / caregiver leave (US) / care leave ¦ |
| 24 | uk | `spanish-taxes.md` | Q29 - 'applied' in both (the UK copy's 'practised' a calque) | the withholding is practised on account / as a final tax | the withholding is applied on account / as a final tax |
| 25 | uk | `04-translate.md` | Q23 - Clause under UK, Section under US, the copy's own default first, never Article | "Clause 2" (not "Article 2" ⏎    for internal refs), "above"/"below" (not "that precedes"/"that follows"). | "Clause 2" (UK default) or ⏎    "Section 2" (US) — never "Article 2" for internal refs; "above"/"below" (not "that ⏎    precedes"/"that follows"). |
| 26 | uk | `04b-translate-gates.md` | Q23 - Clause under UK, Section under US, the copy's own default first, never Article | set out in Clause Error: Reference source not ⏎    found" — the target clause | set out in Clause Error: Reference source not ⏎    found" (UK default) / "...in Section Error: Reference source not found" (US) — the ⏎    target clause |
| 27 | uk | `04b-translate-gates.md` | Q23 - Clause under UK, Section under US, the copy's own default first, never Article | with the correct clause number (e.g. "Clause 8.1"). | with the correct clause number (e.g. "Clause 8.1" ⏎    under UK default; "Section 8.1" under --variant us). |
| 28 | uk | `03-lexicons-and-segments.md` | Q23 - Clause under UK, Section under US, the copy's own default first, never Article | pair `Clause 12 → Clause 13` in English, because character-level edits ⏎    do not survive | pair `Clause 12 → Clause 13` in English (UK default; US: `Section 12 → Section 13`), ⏎    because character-level edits do not survive |
| 29 | uk | `chinese-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ 交割日 ¦ completion / closing date ¦ | ¦ 交割日 ¦ completion date (UK default) / closing date (US) ¦ |
| 30 | uk | `chinese-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 赔偿 / 补偿 ¦ indemnity ¦ | ¦ 赔偿 / 补偿 ¦ indemnity (UK default) / indemnification (US) ¦ |
| 31 | uk | `chinese-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 赔偿 ¦ INDEMNIFICATION ¦ | ¦ 赔偿 ¦ INDEMNITY (UK default) / INDEMNIFICATION (US) ¦ |
| 32 | uk | `chinese-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ 施工进度计划 ¦ programme (UK) / program (US) of works ¦ | ¦ 施工进度计划 ¦ programme of works (UK default) / program of works (US) ¦ |
| 33 | uk | `chinese-general-legal.md` | Q23 - Clause under UK, Section under US, as the US copy's row already says | ¦ 条款 / 规定 ¦ clause / provision ¦ | ¦ 条款 / 规定 ¦ Clause (UK default) / Section (US) / provision ¦ |
| 34 | uk | `chinese-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ 条 ¦ article / section ¦ | ¦ 条 ¦ article / section (both variants) ¦ |
| 35 | uk | `chinese-general-legal.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 赔偿 / 补偿 ¦ indemnity / compensation ¦ | ¦ 赔偿 / 补偿 ¦ indemnity (UK default) / indemnification (US) / compensation ¦ |
| 36 | uk | `chinese-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ 使用权 / 许可 ¦ RIGHT OF USE / LICENCE ¦ | ¦ 使用权 / 许可 ¦ RIGHT OF USE / LICENCE (UK default) / LICENSE (US) ¦ |
| 37 | uk | `chinese-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 赔偿 / 补偿 ¦ indemnity / compensation ¦ | ¦ 赔偿 / 补偿 ¦ indemnity (UK default) / indemnification (US) / compensation ¦ |
| 38 | uk | `chinese-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 免责声明 ¦ indemnity / hold harmless undertaking ¦ | ¦ 免责声明 ¦ indemnity (UK default) / indemnification (US) / hold harmless undertaking ¦ |
| 39 | uk | `chinese-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 赔偿 ¦ INDEMNITY ¦ | ¦ 赔偿 ¦ INDEMNITY (UK default) / INDEMNIFICATION (US) ¦ |
| 40 | uk | `chinese-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 赔偿 / 补偿 ¦ indemnity / compensation ¦ | ¦ 赔偿 / 补偿 ¦ indemnity (UK default) / indemnification (US) / compensation ¦ |
| 41 | uk | `chinese-transport-and-insurance.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an insurer's indemnity | ¦ 保险赔偿 / 理赔 ¦ indemnity / claim payment ¦ | ¦ 保险赔偿 / 理赔 ¦ indemnity (both variants) / claim payment ¦ |
| 42 | uk | `dutch-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ schadevergoeding op basis van vrijwaring ¦ indemnity ¦ | ¦ schadevergoeding op basis van vrijwaring ¦ indemnity (UK default) / indemnification (US) ¦ |
| 43 | uk | `dutch-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ VRIJWARING ¦ INDEMNIFICATION ¦ | ¦ VRIJWARING ¦ INDEMNITY (UK default) / INDEMNIFICATION (US) ¦ |
| 44 | uk | `dutch-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ planning / uitvoeringsplanning ¦ programme / construction schedule ¦ ¦ | ¦ planning / uitvoeringsplanning ¦ programme (UK default) / program (US) / construction schedule ¦ ¦ |
| 45 | uk | `dutch-energy-infrastructure.md` | Q24 - licence/license whole, the copy's own default first | ¦ vergunning (Energiewet) ¦ licence / permit (Energy Act) ¦ ¦ | ¦ vergunning (Energiewet) ¦ licence (UK default) / license (US) / permit (Energy Act) ¦ ¦ |
| 46 | uk | `dutch-finance-banking.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ regres ¦ recourse / indemnity ¦ ¦ | ¦ regres ¦ recourse / indemnity (UK default) / indemnification (US) ¦ ¦ |
| 47 | uk | `dutch-finance-banking.md` | Q24 - licence/license whole, the copy's own default first | ¦ vergunning ¦ licence / authorisation ¦ ¦ | ¦ vergunning ¦ licence (UK default) / license (US) / authorisation ¦ ¦ |
| 48 | uk | `dutch-general-legal.md` | Q23 - Clause under UK, Section under US, as the US copy's row already says | ¦ Artikel (intern in contract) ¦ Clause ¦ English drafting convention ¦ | ¦ Artikel (intern in contract) ¦ Clause (UK default) / Section (US) ¦ English drafting convention ¦ |
| 49 | uk | `dutch-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ Artikel (wetgeving) ¦ Article / Section ¦ ¦ | ¦ Artikel (wetgeving) ¦ Article / Section (both variants) ¦ ¦ |
| 50 | uk | `dutch-general-legal.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ Bijlage ¦ Schedule (UK) / Annex (EU/international) ¦ ¦ | ¦ Bijlage ¦ Schedule (UK default) / Exhibit (US) / Annex (EU/international) ¦ ¦ |
| 51 | uk | `dutch-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ licentie ¦ licence ¦ Non-exclusive licence — no statutory form; exclusive licence requires written agreement ¦ | ¦ licentie ¦ licence (UK default) / license (US) ¦ Non-exclusive licence — no statutory form; exclusive licence requires written agreement ¦ |
| 52 | uk | `dutch-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ licentie / licentieovereenkomst ¦ licence / licence agreement ¦ ¦ | ¦ licentie / licentieovereenkomst ¦ licence (UK default) / license (US) / licence agreement ¦ ¦ |
| 53 | uk | `dutch-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ gebruiksrecht / licentie ¦ right of use / licence ¦ ¦ | ¦ gebruiksrecht / licentie ¦ right of use / licence (UK default) / license (US) ¦ ¦ |
| 54 | uk | `dutch-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ vrijwaring ¦ indemnity ¦ | ¦ vrijwaring ¦ indemnity (UK default) / indemnification (US) ¦ |
| 55 | uk | `dutch-ndas-service-agreements.md` | Q24 - licence/license whole, the copy's own default first | ¦ licentie / gebruiksrecht ¦ licence / right of use ¦ | ¦ licentie / gebruiksrecht ¦ licence (UK default) / license (US) / right of use ¦ |
| 56 | uk | `dutch-transport-and-insurance.md` | Q24 - licence/license whole, the copy's own default first | ¦ vergunning ¦ licence / authorisation ¦ Required to carry on insurance business ¦ | ¦ vergunning ¦ licence (UK default) / license (US) / authorisation ¦ Required to carry on insurance business ¦ |
| 57 | uk | `finnish-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ completion-oikaisu / closing-oikaisu ¦ completion / closing adjustment ¦ | ¦ completion-oikaisu / closing-oikaisu ¦ completion adjustment (UK default) / closing adjustment (US) ¦ |
| 58 | uk | `finnish-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ täytäntöönpanopäivä ¦ completion / closing date ¦ | ¦ täytäntöönpanopäivä ¦ completion date (UK default) / closing date (US) ¦ |
| 59 | uk | `finnish-employment.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ optio-ohjelma ¦ stock option programme (UK) / program (US) ¦ | ¦ optio-ohjelma ¦ stock option programme (UK default) / stock option program (US) ¦ |
| 60 | uk | `finnish-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ sähkön tuotantolupa ¦ electricity production licence (UK) / license (US) ¦ | ¦ sähkön tuotantolupa ¦ electricity production licence (UK default) / electricity production license (US) ¦ |
| 61 | uk | `finnish-finance-banking.md` | Q24 - licence/license whole, the copy's own default first | ¦ toimilupa ¦ authorisation / licence ¦ | ¦ toimilupa ¦ authorisation / licence (UK default) / license (US) ¦ |
| 62 | uk | `finnish-general-legal.md` | Q23 - Clause under UK, Section under US, as the US copy's row already says | ¦ ehto / sopimusehto ¦ clause / provision ¦ | ¦ ehto / sopimusehto ¦ Clause (UK default) / Section (US) / provision ¦ |
| 63 | uk | `finnish-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ pykälä / § ¦ section / article ¦ | ¦ pykälä / § ¦ section (both variants) / article ¦ |
| 64 | uk | `finnish-general-legal.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ vahingonkorvaus ¦ indemnity / compensation / damages ¦ | ¦ vahingonkorvaus ¦ indemnity (UK default) / indemnification (US) / compensation / damages ¦ |
| 65 | uk | `finnish-ip-it-technology.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ lisenssin myöntäminen ¦ GRANT OF LICENCE / LICENSE ¦ | ¦ lisenssin myöntäminen ¦ GRANT OF LICENCE (UK default) / GRANT OF LICENSE (US) ¦ |
| 66 | uk | `finnish-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ vastine ¦ answer / defence ¦ | ¦ vastine ¦ answer / defence (UK default) / defense (US) ¦ |
| 67 | uk | `finnish-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ vahingonkorvausvelvollisuus / vapauttamisvelvollisuus ¦ indemnity ¦ | ¦ vahingonkorvausvelvollisuus / vapauttamisvelvollisuus ¦ indemnity (UK default) / indemnification (US) ¦ |
| 68 | uk | `finnish-transport-and-insurance.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an insurer's indemnity | ¦ vakuutuskorvaus ¦ insurance proceeds / indemnity ¦ | ¦ vakuutuskorvaus ¦ insurance proceeds / indemnity (both variants) ¦ |
| 69 | uk | `french-corporate-ma-jv.md` | Q22 - completion keyed to UK, closing to US | ¦ RÉALISATION ¦ COMPLETION ¦ | ¦ RÉALISATION ¦ COMPLETION (UK default) / CLOSING (US) ¦ |
| 70 | uk | `french-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ INDEMNISATION ¦ INDEMNIFICATION ¦ | ¦ INDEMNISATION ¦ INDEMNITY (UK default) / INDEMNIFICATION (US) ¦ |
| 71 | uk | `french-finance-banking.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ annexe / supplément ¦ schedule / supplement ¦ | ¦ annexe / supplément ¦ schedule (UK default) / exhibit (US) / supplement ¦ |
| 72 | uk | `french-general-legal.md` | Q23 - Clause under UK, Section under US, as the US copy's row already says | ¦ Article (internal) ¦ Clause ¦ | ¦ Article (internal) ¦ Clause (UK default) / Section (US) ¦ |
| 73 | uk | `french-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ Article (legislation) ¦ Article / Section ¦ | ¦ Article (legislation) ¦ Article / Section (both variants) ¦ |
| 74 | uk | `french-general-legal.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ Annexe ¦ Schedule (UK) / Annex (EU/international) ¦ | ¦ Annexe ¦ Schedule (UK default) / Exhibit (US) / Annex (EU/international) ¦ |
| 75 | uk | `french-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ DROIT D'UTILISATION / LICENCE ¦ RIGHT OF USE / LICENCE ¦ | ¦ DROIT D'UTILISATION / LICENCE ¦ RIGHT OF USE / LICENCE (UK default) / LICENSE (US) ¦ |
| 76 | uk | `french-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ moyen de défense ¦ defence / ground of defence ¦ Legal point raised in defence ¦ | ¦ moyen de défense ¦ defence (UK default) / defense (US) / ground of defence ¦ Legal point raised in defence ¦ |
| 77 | uk | `french-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ indemnité / clause d'indemnisation ¦ indemnity ¦ | ¦ indemnité / clause d'indemnisation ¦ indemnity (UK default) / indemnification (US) ¦ |
| 78 | uk | `french-transport-and-insurance.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an insurer's indemnity | ¦ indemnité / indemnisation ¦ indemnity / claim payment ¦ | ¦ indemnité / indemnisation ¦ indemnity (both variants) / claim payment ¦ |
| 79 | uk | `german-corporate-ma-jv.md` | Q22 - completion keyed to UK, closing to US | ¦ VOLLZUG ¦ COMPLETION ¦ | ¦ VOLLZUG ¦ COMPLETION (UK default) / CLOSING (US) ¦ |
| 80 | uk | `german-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ FREISTELLUNG ¦ INDEMNIFICATION ¦ | ¦ FREISTELLUNG ¦ INDEMNITY (UK default) / INDEMNIFICATION (US) ¦ |
| 81 | uk | `german-general-legal.md` | Q23 - Clause under UK, Section under US, as the US copy's row already says | ¦ Ziffer / Klausel (internal) ¦ Clause ¦ | ¦ Ziffer / Klausel (internal) ¦ Clause (UK default) / Section (US) ¦ |
| 82 | uk | `german-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ Artikel / § / Paragraph (legislation) ¦ Article / Section ¦ | ¦ Artikel / § / Paragraph (legislation) ¦ Article / Section (both variants) ¦ |
| 83 | uk | `german-general-legal.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ Anlage ¦ Schedule (UK) / Annex (EU/international) ¦ | ¦ Anlage ¦ Schedule (UK default) / Exhibit (US) / Annex (EU/international) ¦ |
| 84 | uk | `german-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ NUTZUNGSRECHT / LIZENZ ¦ RIGHT OF USE / LICENCE ¦ | ¦ NUTZUNGSRECHT / LIZENZ ¦ RIGHT OF USE / LICENCE (UK default) / LICENSE (US) ¦ |
| 85 | uk | `german-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ Klageerwiderung ¦ defence / response to claim ¦ ¦ | ¦ Klageerwiderung ¦ defence (UK default) / defense (US) / response to claim ¦ ¦ |
| 86 | uk | `german-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ Freistellung / Freihaltung ¦ indemnity / hold harmless ¦ ¦ | ¦ Freistellung / Freihaltung ¦ indemnity (UK default) / indemnification (US) / hold harmless ¦ ¦ |
| 87 | uk | `german-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ Schadloshaltung ¦ indemnification ¦ ¦ | ¦ Schadloshaltung ¦ indemnity (UK default) / indemnification (US) ¦ ¦ |
| 88 | uk | `german-litigation-settlement.md` | Q14 of hop LT - 20.7 - an arbitration clause in both variants, written whole | ¦ Schiedsvereinbarung / Schiedsklausel ¦ arbitration agreement / clause ¦ ¦ | ¦ Schiedsvereinbarung / Schiedsklausel ¦ arbitration agreement / arbitration clause ¦ ¦ |
| 89 | uk | `german-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ Freistellungserklärung ¦ indemnity / hold harmless undertaking ¦ ¦ | ¦ Freistellungserklärung ¦ indemnity (UK default) / indemnification (US) / hold harmless undertaking ¦ ¦ |
| 90 | uk | `german-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ FREISTELLUNG ¦ INDEMNITY ¦ ¦ | ¦ FREISTELLUNG ¦ INDEMNITY (UK default) / INDEMNIFICATION (US) ¦ ¦ |
| 91 | uk | `german-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ Freistellung ¦ indemnity ¦ | ¦ Freistellung ¦ indemnity (UK default) / indemnification (US) ¦ |
| 92 | uk | `german-permitting-environmental.md` | Q24 - licence/license whole, the copy's own default first | ¦ wasserrechtliche Erlaubnis / Bewilligung ¦ water-law permit / licence ¦ | ¦ wasserrechtliche Erlaubnis / Bewilligung ¦ water-law permit / licence (UK default) / license (US) ¦ |
| 93 | uk | `german-transport-and-insurance.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an insurer's indemnity | ¦ Versicherungsleistung / Entschädigung ¦ indemnity / claim payment ¦ | ¦ Versicherungsleistung / Entschädigung ¦ indemnity (both variants) / claim payment ¦ |
| 94 | uk | `hungarian-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ closing-kiigazítás ¦ completion / closing adjustment ¦ | ¦ closing-kiigazítás ¦ completion adjustment (UK default) / closing adjustment (US) ¦ |
| 95 | uk | `hungarian-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ zárás napja ¦ completion / closing date ¦ | ¦ zárás napja ¦ completion date (UK default) / closing date (US) ¦ |
| 96 | uk | `hungarian-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ KÁRTALANÍTÁS ¦ INDEMNIFICATION ¦ | ¦ KÁRTALANÍTÁS ¦ INDEMNITY (UK default) / INDEMNIFICATION (US) ¦ |
| 97 | uk | `hungarian-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ villamosenergia-termelési engedély ¦ electricity generation licence (UK) / license (US) ¦ | ¦ villamosenergia-termelési engedély ¦ electricity generation licence (UK default) / electricity generation license (US) ¦ |
| 98 | uk | `hungarian-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ villamosenergia-kereskedelmi engedély ¦ electricity trading licence (UK) / license (US) ¦ | ¦ villamosenergia-kereskedelmi engedély ¦ electricity trading licence (UK default) / electricity trading license (US) ¦ |
| 99 | uk | `hungarian-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ elosztói engedély ¦ distribution licence (UK) / license (US) ¦ | ¦ elosztói engedély ¦ distribution licence (UK default) / distribution license (US) ¦ |
| 100 | uk | `hungarian-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | *(not quoted - one word of this energy-licence row is on the private descriptor list; the rewrite is the one of the three rows beside it: the licence written out whole, own default first)* | *(not quoted - one word of this energy-licence row is on the private descriptor list; the rewrite is the one of the three rows beside it: the licence written out whole, own default first)* |
| 101 | uk | `hungarian-general-legal.md` | Q23 - Clause under UK, Section under US, as the US copy's row already says | ¦ rendelkezés / kikötés ¦ clause / provision ¦ | ¦ rendelkezés / kikötés ¦ Clause (UK default) / Section (US) / provision ¦ |
| 102 | uk | `hungarian-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ szakasz / § ¦ section / article ¦ | ¦ szakasz / § ¦ section (both variants) / article ¦ |
| 103 | uk | `hungarian-general-legal.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ kártérítés / kártalanítás ¦ indemnity / compensation / damages ¦ | ¦ kártérítés / kártalanítás ¦ indemnity (UK default) / indemnification (US) / compensation / damages ¦ |
| 104 | uk | `hungarian-ip-it-technology.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ védjegylicencia / védjegyhasználati szerződés ¦ trade mark (UK) / trademark (US) licence (UK) / license (US) ¦ | ¦ védjegylicencia / védjegyhasználati szerződés ¦ trade mark licence (UK default) / trademark license (US) ¦ |
| 105 | uk | `hungarian-ip-it-technology.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ szerzői jogi licencia / felhasználási szerződés ¦ copyright licence (UK) / license (US) ¦ | ¦ szerzői jogi licencia / felhasználási szerződés ¦ copyright licence (UK default) / copyright license (US) ¦ |
| 106 | uk | `hungarian-ip-it-technology.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ kártalanítás ¦ INDEMNIFICATION ¦ | ¦ kártalanítás ¦ INDEMNITY (UK default) / INDEMNIFICATION (US) ¦ |
| 107 | uk | `hungarian-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ mentesítési kötelezettség ¦ indemnity ¦ | ¦ mentesítési kötelezettség ¦ indemnity (UK default) / indemnification (US) ¦ |
| 108 | uk | `hungarian-transport-and-insurance.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ kártérítés ¦ indemnification / compensation ¦ | ¦ kártérítés ¦ indemnity (UK default) / indemnification (US) / compensation ¦ |
| 109 | uk | `italian-corporate-ma-jv.md` | Q22 - completion keyed to UK, closing to US | ¦ CLOSING ¦ COMPLETION ¦ | ¦ CLOSING ¦ COMPLETION (UK default) / CLOSING (US) ¦ |
| 110 | uk | `italian-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ INDENNIZZO ¦ INDEMNIFICATION ¦ | ¦ INDENNIZZO ¦ INDEMNITY (UK default) / INDEMNIFICATION (US) ¦ |
| 111 | uk | `italian-finance-banking.md` | Q24 - licence/license whole, the copy's own default first | ¦ licenza ¦ licence / authorisation (sanctions context) ¦ Sanctions exception permission ¦ | ¦ licenza ¦ licence (UK default) / license (US) / authorisation (sanctions context) ¦ Sanctions exception permission ¦ |
| 112 | uk | `italian-finance-banking.md` | Q24 - licence/license whole, the copy's own default first | ¦ autorizzazione ¦ licence / authorisation ¦ Sanctions permission ¦ | ¦ autorizzazione ¦ licence (UK default) / license (US) / authorisation ¦ Sanctions permission ¦ |
| 113 | uk | `italian-finance-banking.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ allegato ¦ schedule ¦ ISDA agreement schedules and amendments ¦ | ¦ allegato ¦ schedule (UK default) / exhibit (US) ¦ ISDA agreement schedules and amendments ¦ |
| 114 | uk | `italian-general-legal.md` | Q23 - Clause under UK, Section under US, as the US copy's row already says | ¦ clausola ¦ clause / term / condition / provision / article (contract drafting) ¦ | ¦ clausola ¦ Clause (UK default) / Section (US) / term / condition / provision / article (contract drafting) ¦ |
| 115 | uk | `italian-general-legal.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ apparenza ¦ color / appearance (apparent legal claim) ¦ | ¦ apparenza ¦ colour (UK default) / color (US) / appearance (apparent legal claim) ¦ |
| 116 | uk | `italian-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an exhibit in evidence | ¦ produzione documentale ¦ exhibit (document adduced as evidence) ¦ | ¦ produzione documentale ¦ exhibit (both variants; document adduced as evidence) ¦ |
| 117 | uk | `italian-general-legal.md` | Q24 - licence/license whole, the copy's own default first | ¦ licenza (esclusiva / non esclusiva) ¦ licence (exclusive / non-exclusive) ¦ | ¦ licenza (esclusiva / non esclusiva) ¦ licence (UK default; exclusive / non-exclusive) / license (US) ¦ |
| 118 | uk | `italian-general-legal.md` | Q23 - Clause under UK, Section under US, as the US copy's row already says | ¦ Articolo (internal) ¦ Clause ¦ | ¦ Articolo (internal) ¦ Clause (UK default) / Section (US) ¦ |
| 119 | uk | `italian-general-legal.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ Allegato ¦ Schedule (UK) / Annex (EU/international) ¦ | ¦ Allegato ¦ Schedule (UK default) / Exhibit (US) / Annex (EU/international) ¦ |
| 120 | uk | `italian-ip-it-technology.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ indennità per violazione IP ¦ indemnity (IP infringement) ¦ Developer indemnity for IP claims ¦ | ¦ indennità per violazione IP ¦ indemnity (UK default; IP infringement) / indemnification (US) ¦ Developer indemnity for IP claims ¦ |
| 121 | uk | `italian-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ manleva ¦ indemnity / hold harmless ¦ Obligation to compensate or protect against liability ¦ | ¦ manleva ¦ indemnity (UK default) / indemnification (US) / hold harmless ¦ Obligation to compensate or protect against liability ¦ |
| 122 | uk | `italian-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ comparsa di risposta ¦ statement of defence / defence ¦ Defendant's formal response ¦ | ¦ comparsa di risposta ¦ statement of defence / defence (UK default) / defense (US) ¦ Defendant's formal response ¦ |
| 123 | uk | `italian-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ eccezione ¦ defence / objection ¦ Response denying liability or raising legal point ¦ | ¦ eccezione ¦ defence (UK default) / defense (US) / objection ¦ Response denying liability or raising legal point ¦ |
| 124 | uk | `italian-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ manleva / indennizzo ¦ indemnity ¦ | ¦ manleva / indennizzo ¦ indemnity (UK default) / indemnification (US) ¦ |
| 125 | uk | `japanese-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ クロージング調整 ¦ completion (UK) / closing (US) adjustment ¦ | ¦ クロージング調整 ¦ completion adjustment (UK default) / closing adjustment (US) ¦ |
| 126 | uk | `japanese-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 補償 ¦ INDEMNIFICATION ¦ | ¦ 補償 ¦ INDEMNITY (UK default) / INDEMNIFICATION (US) ¦ |
| 127 | uk | `japanese-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ 電気事業許可 ¦ electricity business licence (UK) / license (US) ¦ | ¦ 電気事業許可 ¦ electricity business licence (UK default) / electricity business license (US) ¦ |
| 128 | uk | `japanese-finance-banking.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ 中期社債プログラム (MTN) ¦ medium-term note programme (UK) / program (US) (MTN) ¦ | ¦ 中期社債プログラム (MTN) ¦ medium-term note programme (UK default) / medium-term note program (US) (MTN) ¦ |
| 129 | uk | `japanese-general-legal.md` | Q23 - Clause under UK, Section under US, as the US copy's row already says | ¦ 条項 / 規定 ¦ clause / provision ¦ | ¦ 条項 / 規定 ¦ Clause (UK default) / Section (US) / provision ¦ |
| 130 | uk | `japanese-general-legal.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 補償 ¦ indemnity / compensation (the obligation to make whole for a loss; distinct from liability in damages for breach) ¦ | ¦ 補償 ¦ indemnity (UK default) / indemnification (US) / compensation (the obligation to make whole for a loss; distinct from liability in damages for breach) ¦ |
| 131 | uk | `japanese-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ 節 ¦ Section ¦ | ¦ 節 ¦ Section (both variants) ¦ |
| 132 | uk | `japanese-ip-it-technology.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ 実施許諾 ¦ GRANT OF LICENCE / LICENSE ¦ | ¦ 実施許諾 ¦ GRANT OF LICENCE (UK default) / GRANT OF LICENSE (US) ¦ |
| 133 | uk | `japanese-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 補償 / 免責補償 ¦ indemnity ¦ | ¦ 補償 / 免責補償 ¦ indemnity (UK default) / indemnification (US) ¦ |
| 134 | uk | `polish-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ zwolnienie z odpowiedzialności / zabezpieczenie (indemnity) ¦ indemnity ¦ | ¦ zwolnienie z odpowiedzialności / zabezpieczenie (indemnity) ¦ indemnity (UK default) / indemnification (US) ¦ |
| 135 | uk | `polish-energy-infrastructure.md` | Q24 - licence/license whole, the copy's own default first | ¦ koncesja ¦ licence / concession ¦ | ¦ koncesja ¦ licence (UK default) / license (US) / concession ¦ |
| 136 | uk | `polish-general-legal.md` | Q23 - Clause under UK, Section under US, as the US copy's row already says | ¦ postanowienie / klauzula ¦ clause / provision ¦ | ¦ postanowienie / klauzula ¦ Clause (UK default) / Section (US) / provision ¦ |
| 137 | uk | `polish-general-legal.md` | Q23 - a Polish contract's paragraph is its clause | ¦ paragraf / § ¦ section / paragraph ¦ | ¦ paragraf / § ¦ Clause (UK default) / Section (US) / paragraph (a statute's §) ¦ |
| 138 | uk | `polish-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ odpowiedź na pozew ¦ statement of defence / defence ¦ | ¦ odpowiedź na pozew ¦ statement of defence / defence (UK default) / defense (US) ¦ |
| 139 | uk | `polish-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ zwolnienie z odpowiedzialności (indemnity) ¦ indemnity ¦ | ¦ zwolnienie z odpowiedzialności (indemnity) ¦ indemnity (UK default) / indemnification (US) ¦ |
| 140 | uk | `polish-transport-and-insurance.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ odszkodowanie ¦ indemnity / compensation ¦ | ¦ odszkodowanie ¦ indemnity (UK default) / indemnification (US) / compensation ¦ |
| 141 | uk | `portuguese-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ INDEMNIZAÇÃO ¦ INDEMNIFICATION ¦ | ¦ INDEMNIZAÇÃO ¦ INDEMNITY (UK default) / INDEMNIFICATION (US) ¦ |
| 142 | uk | `portuguese-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ programa de trabalhos ¦ programme (UK) / program (US) of works ¦ | ¦ programa de trabalhos ¦ programme of works (UK default) / program of works (US) ¦ |
| 143 | uk | `portuguese-energy-infrastructure.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a timetable | ¦ cronograma ¦ schedule / timeline ¦ | ¦ cronograma ¦ schedule (both variants) / timeline ¦ |
| 144 | uk | `portuguese-general-legal.md` | Q23 - Clause under UK, Section under US, as the US copy's row already says | ¦ cláusula / disposição ¦ clause / provision ¦ | ¦ cláusula / disposição ¦ Clause (UK default) / Section (US) / provision ¦ |
| 145 | uk | `portuguese-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ artigo ¦ article / section ¦ | ¦ artigo ¦ article / section (both variants) ¦ |
| 146 | uk | `portuguese-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ DIREITO DE UTILIZAÇÃO / LICENÇA ¦ RIGHT OF USE / LICENCE ¦ | ¦ DIREITO DE UTILIZAÇÃO / LICENÇA ¦ RIGHT OF USE / LICENCE (UK default) / LICENSE (US) ¦ |
| 147 | uk | `portuguese-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ contestação ¦ answer / defence ¦ ¦ | ¦ contestação ¦ answer / defence (UK default) / defense (US) ¦ ¦ |
| 148 | uk | `portuguese-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ indemnização ¦ indemnity / damages ¦ ¦ | ¦ indemnização ¦ indemnity (UK default) / indemnification (US) / damages ¦ ¦ |
| 149 | uk | `portuguese-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ indemnização / compensação ¦ indemnity / compensation ¦ | ¦ indemnização / compensação ¦ indemnity (UK default) / indemnification (US) / compensation ¦ |
| 150 | uk | `portuguese-transport-and-insurance.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an insurer's indemnity | ¦ indemnização / prestação do seguro ¦ indemnity / claim payment ¦ | ¦ indemnização / prestação do seguro ¦ indemnity (both variants) / claim payment ¦ |
| 151 | uk | `spanish-corporate-ma-jv.md` | Q22 - completion keyed to UK, closing to US | ¦ CIERRE ¦ COMPLETION ¦ | ¦ CIERRE ¦ COMPLETION (UK default) / CLOSING (US) ¦ |
| 152 | uk | `spanish-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ INDEMNIZACIÓN ¦ INDEMNIFICATION ¦ | ¦ INDEMNIZACIÓN ¦ INDEMNITY (UK default) / INDEMNIFICATION (US) ¦ |
| 153 | uk | `spanish-finance-banking.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ suplemento / anexo ¦ schedule / supplement ¦ | ¦ suplemento / anexo ¦ schedule (UK default) / exhibit (US) / supplement ¦ |
| 154 | uk | `spanish-general-legal.md` | Q23 - Clause under UK, Section under US, as the US copy's row already says | ¦ Cláusula / Artículo (internal) ¦ Clause ¦ | ¦ Cláusula / Artículo (internal) ¦ Clause (UK default) / Section (US) ¦ |
| 155 | uk | `spanish-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ Artículo (legislation) ¦ Article / Section ¦ | ¦ Artículo (legislation) ¦ Article / Section (both variants) ¦ |
| 156 | uk | `spanish-general-legal.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ Anexo ¦ Schedule (UK) / Annex (EU/international) ¦ | ¦ Anexo ¦ Schedule (UK default) / Exhibit (US) / Annex (EU/international) ¦ |
| 157 | uk | `spanish-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ DERECHO DE USO / LICENCIA ¦ RIGHT OF USE / LICENCE ¦ | ¦ DERECHO DE USO / LICENCIA ¦ RIGHT OF USE / LICENCE (UK default) / LICENSE (US) ¦ |
| 158 | uk | `spanish-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ contestación a la demanda ¦ answer / defence ¦ ¦ | ¦ contestación a la demanda ¦ answer / defence (UK default) / defense (US) ¦ ¦ |
| 159 | uk | `spanish-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ indemnización ¦ indemnity / damages ¦ ¦ | ¦ indemnización ¦ indemnity (UK default) / indemnification (US) / damages ¦ ¦ |
| 160 | uk | `spanish-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ indemnización ¦ indemnity ¦ | ¦ indemnización ¦ indemnity (UK default) / indemnification (US) ¦ |
| 161 | uk | `spanish-transport-and-insurance.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an insurer's indemnity | ¦ indemnización ¦ indemnity / claim payment ¦ | ¦ indemnización ¦ indemnity (both variants) / claim payment ¦ |
| 162 | us | `chinese-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ 交割日 ¦ completion / closing date ¦ | ¦ 交割日 ¦ closing date (US default) / completion date (UK) ¦ |
| 163 | us | `chinese-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 赔偿 / 补偿 ¦ indemnity ¦ | ¦ 赔偿 / 补偿 ¦ indemnification (US default) / indemnity (UK) ¦ |
| 164 | us | `chinese-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 赔偿 ¦ INDEMNIFICATION ¦ | ¦ 赔偿 ¦ INDEMNIFICATION (US default) / INDEMNITY (UK) ¦ |
| 165 | us | `chinese-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ 施工进度计划 ¦ programme (UK) / program (US) of works ¦ | ¦ 施工进度计划 ¦ program of works (US default) / programme of works (UK) ¦ |
| 166 | us | `chinese-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ 条 ¦ article / section ¦ | ¦ 条 ¦ article / section (both variants) ¦ |
| 167 | us | `chinese-general-legal.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 赔偿 / 补偿 ¦ indemnity / compensation ¦ | ¦ 赔偿 / 补偿 ¦ indemnification (US default) / indemnity (UK) / compensation ¦ |
| 168 | us | `chinese-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ 使用权 / 许可 ¦ RIGHT OF USE / LICENSE ¦ | ¦ 使用权 / 许可 ¦ RIGHT OF USE / LICENSE (US default) / LICENCE (UK) ¦ |
| 169 | us | `chinese-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 赔偿 / 补偿 ¦ indemnity / compensation ¦ | ¦ 赔偿 / 补偿 ¦ indemnification (US default) / indemnity (UK) / compensation ¦ |
| 170 | us | `chinese-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 免责声明 ¦ indemnity / hold harmless undertaking ¦ | ¦ 免责声明 ¦ indemnification (US default) / indemnity (UK) / hold harmless undertaking ¦ |
| 171 | us | `chinese-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 赔偿 ¦ INDEMNITY ¦ | ¦ 赔偿 ¦ INDEMNIFICATION (US default) / INDEMNITY (UK) ¦ |
| 172 | us | `chinese-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 赔偿 / 补偿 ¦ indemnity / compensation ¦ | ¦ 赔偿 / 补偿 ¦ indemnification (US default) / indemnity (UK) / compensation ¦ |
| 173 | us | `chinese-transport-and-insurance.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an insurer's indemnity | ¦ 保险赔偿 / 理赔 ¦ indemnity / claim payment ¦ | ¦ 保险赔偿 / 理赔 ¦ indemnity (both variants) / claim payment ¦ |
| 174 | us | `dutch-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ schadevergoeding op basis van vrijwaring ¦ indemnity ¦ | ¦ schadevergoeding op basis van vrijwaring ¦ indemnification (US default) / indemnity (UK) ¦ |
| 175 | us | `dutch-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ VRIJWARING ¦ INDEMNIFICATION ¦ | ¦ VRIJWARING ¦ INDEMNIFICATION (US default) / INDEMNITY (UK) ¦ |
| 176 | us | `dutch-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ planning / uitvoeringsplanning ¦ program / construction schedule ¦ ¦ | ¦ planning / uitvoeringsplanning ¦ program (US default) / programme (UK) / construction schedule ¦ ¦ |
| 177 | us | `dutch-energy-infrastructure.md` | Q24 - licence/license whole, the copy's own default first | ¦ vergunning (Energiewet) ¦ license / permit (Energy Act) ¦ ¦ | ¦ vergunning (Energiewet) ¦ license (US default) / licence (UK) / permit (Energy Act) ¦ ¦ |
| 178 | us | `dutch-finance-banking.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ regres ¦ recourse / indemnity ¦ ¦ | ¦ regres ¦ recourse / indemnification (US default) / indemnity (UK) ¦ ¦ |
| 179 | us | `dutch-finance-banking.md` | Q24 - licence/license whole, the copy's own default first | ¦ vergunning ¦ license / authorization ¦ ¦ | ¦ vergunning ¦ license (US default) / licence (UK) / authorization ¦ ¦ |
| 180 | us | `dutch-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ Artikel (wetgeving) ¦ Article / Section ¦ ¦ | ¦ Artikel (wetgeving) ¦ Article / Section (both variants) ¦ ¦ |
| 181 | us | `dutch-general-legal.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ Bijlage ¦ Schedule (US/UK) / Annex (EU/international) ¦ ¦ | ¦ Bijlage ¦ Exhibit (US default) / Schedule (UK; also US) / Annex (EU/international) ¦ ¦ |
| 182 | us | `dutch-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ licentie ¦ license ¦ Non-exclusive license — no statutory form; exclusive license requires written agreement ¦ | ¦ licentie ¦ license (US default) / licence (UK) ¦ Non-exclusive license — no statutory form; exclusive license requires written agreement ¦ |
| 183 | us | `dutch-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ licentie / licentieovereenkomst ¦ license / license agreement ¦ ¦ | ¦ licentie / licentieovereenkomst ¦ license (US default) / licence (UK) / license agreement ¦ ¦ |
| 184 | us | `dutch-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ gebruiksrecht / licentie ¦ right of use / license ¦ ¦ | ¦ gebruiksrecht / licentie ¦ right of use / license (US default) / licence (UK) ¦ ¦ |
| 185 | us | `dutch-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ vrijwaring ¦ indemnity ¦ | ¦ vrijwaring ¦ indemnification (US default) / indemnity (UK) ¦ |
| 186 | us | `dutch-ndas-service-agreements.md` | Q24 - licence/license whole, the copy's own default first | ¦ licentie / gebruiksrecht ¦ license / right of use ¦ | ¦ licentie / gebruiksrecht ¦ license (US default) / licence (UK) / right of use ¦ |
| 187 | us | `dutch-transport-and-insurance.md` | Q24 - licence/license whole, the copy's own default first | ¦ vergunning ¦ license / authorization ¦ Required to carry on insurance business ¦ | ¦ vergunning ¦ license (US default) / licence (UK) / authorization ¦ Required to carry on insurance business ¦ |
| 188 | us | `finnish-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ completion-oikaisu / closing-oikaisu ¦ completion / closing adjustment ¦ | ¦ completion-oikaisu / closing-oikaisu ¦ closing adjustment (US default) / completion adjustment (UK) ¦ |
| 189 | us | `finnish-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ täytäntöönpanopäivä ¦ completion / closing date ¦ | ¦ täytäntöönpanopäivä ¦ closing date (US default) / completion date (UK) ¦ |
| 190 | us | `finnish-employment.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ optio-ohjelma ¦ stock option programme (UK) / program (US) ¦ | ¦ optio-ohjelma ¦ stock option program (US default) / stock option programme (UK) ¦ |
| 191 | us | `finnish-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ sähkön tuotantolupa ¦ electricity production licence (UK) / license (US) ¦ | ¦ sähkön tuotantolupa ¦ electricity production license (US default) / electricity production licence (UK) ¦ |
| 192 | us | `finnish-finance-banking.md` | Q24 - licence/license whole, the copy's own default first | ¦ toimilupa ¦ authorization / license ¦ | ¦ toimilupa ¦ authorization / license (US default) / licence (UK) ¦ |
| 193 | us | `finnish-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ pykälä / § ¦ section / article ¦ | ¦ pykälä / § ¦ section (both variants) / article ¦ |
| 194 | us | `finnish-general-legal.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ vahingonkorvaus ¦ indemnity / compensation / damages ¦ | ¦ vahingonkorvaus ¦ indemnification (US default) / indemnity (UK) / compensation / damages ¦ |
| 195 | us | `finnish-general-legal.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ lisäsopimus / liite ¦ addendum / Schedule (US/UK) / Annex (EU/international) ¦ | ¦ lisäsopimus / liite ¦ addendum / Exhibit (US default) / Schedule (UK; also US) / Annex (EU/international) ¦ |
| 196 | us | `finnish-ip-it-technology.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ lisenssin myöntäminen ¦ GRANT OF LICENSE / LICENSE ¦ | ¦ lisenssin myöntäminen ¦ GRANT OF LICENSE (US default) / GRANT OF LICENCE (UK) ¦ |
| 197 | us | `finnish-ip-it-technology.md` | Q24 - and the heading a blanket pass left as LICENSE / LICENSE, as every other IP sub-lexicon gives it | ¦ käyttöoikeus / lisenssi ¦ LICENSE / LICENSE ¦ | ¦ käyttöoikeus / lisenssi ¦ RIGHT OF USE / LICENSE (US default) / LICENCE (UK) ¦ |
| 198 | us | `finnish-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ vastine ¦ answer / defense ¦ | ¦ vastine ¦ answer / defense (US default) / defence (UK) ¦ |
| 199 | us | `finnish-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ vahingonkorvausvelvollisuus / vapauttamisvelvollisuus ¦ indemnity ¦ | ¦ vahingonkorvausvelvollisuus / vapauttamisvelvollisuus ¦ indemnification (US default) / indemnity (UK) ¦ |
| 200 | us | `finnish-transport-and-insurance.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an insurer's indemnity | ¦ vakuutuskorvaus ¦ insurance proceeds / indemnity ¦ | ¦ vakuutuskorvaus ¦ insurance proceeds / indemnity (both variants) ¦ |
| 201 | us | `french-corporate-ma-jv.md` | Q22 - completion keyed to UK, closing to US | ¦ RÉALISATION ¦ COMPLETION ¦ | ¦ RÉALISATION ¦ CLOSING (US default) / COMPLETION (UK) ¦ |
| 202 | us | `french-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ INDEMNISATION ¦ INDEMNIFICATION ¦ | ¦ INDEMNISATION ¦ INDEMNIFICATION (US default) / INDEMNITY (UK) ¦ |
| 203 | us | `french-finance-banking.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ annexe / supplément ¦ schedule / supplement ¦ | ¦ annexe / supplément ¦ exhibit (US default) / schedule (UK) / supplement ¦ |
| 204 | us | `french-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ Article (legislation) ¦ Article / Section ¦ | ¦ Article (legislation) ¦ Article / Section (both variants) ¦ |
| 205 | us | `french-general-legal.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ Annexe ¦ Schedule (US/UK) / Annex (EU/international) ¦ | ¦ Annexe ¦ Exhibit (US default) / Schedule (UK; also US) / Annex (EU/international) ¦ |
| 206 | us | `french-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ DROIT D'UTILISATION / LICENCE ¦ RIGHT OF USE / LICENSE ¦ | ¦ DROIT D'UTILISATION / LICENCE ¦ RIGHT OF USE / LICENSE (US default) / LICENCE (UK) ¦ |
| 207 | us | `french-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ moyen de défense ¦ defense / ground of defense ¦ Legal point raised in defense ¦ | ¦ moyen de défense ¦ defense (US default) / defence (UK) / ground of defense ¦ Legal point raised in defense ¦ |
| 208 | us | `french-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ indemnité / clause d'indemnisation ¦ indemnity ¦ | ¦ indemnité / clause d'indemnisation ¦ indemnification (US default) / indemnity (UK) ¦ |
| 209 | us | `french-transport-and-insurance.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an insurer's indemnity | ¦ indemnité / indemnisation ¦ indemnity / claim payment ¦ | ¦ indemnité / indemnisation ¦ indemnity (both variants) / claim payment ¦ |
| 210 | us | `german-corporate-ma-jv.md` | Q22 - completion keyed to UK, closing to US | ¦ VOLLZUG ¦ COMPLETION ¦ | ¦ VOLLZUG ¦ CLOSING (US default) / COMPLETION (UK) ¦ |
| 211 | us | `german-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ FREISTELLUNG ¦ INDEMNIFICATION ¦ | ¦ FREISTELLUNG ¦ INDEMNIFICATION (US default) / INDEMNITY (UK) ¦ |
| 212 | us | `german-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ Artikel / § / Paragraph (legislation) ¦ Article / Section ¦ | ¦ Artikel / § / Paragraph (legislation) ¦ Article / Section (both variants) ¦ |
| 213 | us | `german-general-legal.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ Anlage ¦ Schedule (US/UK) / Annex (EU/international) ¦ | ¦ Anlage ¦ Exhibit (US default) / Schedule (UK; also US) / Annex (EU/international) ¦ |
| 214 | us | `german-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ NUTZUNGSRECHT / LIZENZ ¦ RIGHT OF USE / LICENSE ¦ | ¦ NUTZUNGSRECHT / LIZENZ ¦ RIGHT OF USE / LICENSE (US default) / LICENCE (UK) ¦ |
| 215 | us | `german-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ Klageerwiderung ¦ defense / response to claim ¦ ¦ | ¦ Klageerwiderung ¦ defense (US default) / defence (UK) / response to claim ¦ ¦ |
| 216 | us | `german-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ Freistellung / Freihaltung ¦ indemnity / hold harmless ¦ ¦ | ¦ Freistellung / Freihaltung ¦ indemnification (US default) / indemnity (UK) / hold harmless ¦ ¦ |
| 217 | us | `german-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ Schadloshaltung ¦ indemnification ¦ ¦ | ¦ Schadloshaltung ¦ indemnification (US default) / indemnity (UK) ¦ ¦ |
| 218 | us | `german-litigation-settlement.md` | Q14 of hop LT - 20.7 - an arbitration clause in both variants, written whole | ¦ Schiedsvereinbarung / Schiedsklausel ¦ arbitration agreement / clause ¦ ¦ | ¦ Schiedsvereinbarung / Schiedsklausel ¦ arbitration agreement / arbitration clause ¦ ¦ |
| 219 | us | `german-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ Freistellungserklärung ¦ indemnity / hold harmless undertaking ¦ ¦ | ¦ Freistellungserklärung ¦ indemnification (US default) / indemnity (UK) / hold harmless undertaking ¦ ¦ |
| 220 | us | `german-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ FREISTELLUNG ¦ INDEMNITY ¦ ¦ | ¦ FREISTELLUNG ¦ INDEMNIFICATION (US default) / INDEMNITY (UK) ¦ ¦ |
| 221 | us | `german-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ Freistellung ¦ indemnity ¦ | ¦ Freistellung ¦ indemnification (US default) / indemnity (UK) ¦ |
| 222 | us | `german-permitting-environmental.md` | Q24 - licence/license whole, the copy's own default first | ¦ wasserrechtliche Erlaubnis / Bewilligung ¦ water-law permit / license ¦ | ¦ wasserrechtliche Erlaubnis / Bewilligung ¦ water-law permit / license (US default) / licence (UK) ¦ |
| 223 | us | `german-transport-and-insurance.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an insurer's indemnity | ¦ Versicherungsleistung / Entschädigung ¦ indemnity / claim payment ¦ | ¦ Versicherungsleistung / Entschädigung ¦ indemnity (both variants) / claim payment ¦ |
| 224 | us | `hungarian-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ closing-kiigazítás ¦ completion / closing adjustment ¦ | ¦ closing-kiigazítás ¦ closing adjustment (US default) / completion adjustment (UK) ¦ |
| 225 | us | `hungarian-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ zárás napja ¦ completion / closing date ¦ | ¦ zárás napja ¦ closing date (US default) / completion date (UK) ¦ |
| 226 | us | `hungarian-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ KÁRTALANÍTÁS ¦ INDEMNIFICATION ¦ | ¦ KÁRTALANÍTÁS ¦ INDEMNIFICATION (US default) / INDEMNITY (UK) ¦ |
| 227 | us | `hungarian-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ villamosenergia-termelési engedély ¦ electricity generation licence (UK) / license (US) ¦ | ¦ villamosenergia-termelési engedély ¦ electricity generation license (US default) / electricity generation licence (UK) ¦ |
| 228 | us | `hungarian-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ villamosenergia-kereskedelmi engedély ¦ electricity trading licence (UK) / license (US) ¦ | ¦ villamosenergia-kereskedelmi engedély ¦ electricity trading license (US default) / electricity trading licence (UK) ¦ |
| 229 | us | `hungarian-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ elosztói engedély ¦ distribution licence (UK) / license (US) ¦ | ¦ elosztói engedély ¦ distribution license (US default) / distribution licence (UK) ¦ |
| 230 | us | `hungarian-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | *(not quoted - one word of this energy-licence row is on the private descriptor list; the rewrite is the one of the three rows beside it: the licence written out whole, own default first)* | *(not quoted - one word of this energy-licence row is on the private descriptor list; the rewrite is the one of the three rows beside it: the licence written out whole, own default first)* |
| 231 | us | `hungarian-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ szakasz / § ¦ section / article ¦ | ¦ szakasz / § ¦ section (both variants) / article ¦ |
| 232 | us | `hungarian-general-legal.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ kártérítés / kártalanítás ¦ indemnity / compensation / damages ¦ | ¦ kártérítés / kártalanítás ¦ indemnification (US default) / indemnity (UK) / compensation / damages ¦ |
| 233 | us | `hungarian-ip-it-technology.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ védjegylicencia / védjegyhasználati szerződés ¦ trade mark (UK) / trademark (US) licence (UK) / license (US) ¦ | ¦ védjegylicencia / védjegyhasználati szerződés ¦ trademark license (US default) / trade mark licence (UK) ¦ |
| 234 | us | `hungarian-ip-it-technology.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ szerzői jogi licencia / felhasználási szerződés ¦ copyright licence (UK) / license (US) ¦ | ¦ szerzői jogi licencia / felhasználási szerződés ¦ copyright license (US default) / copyright licence (UK) ¦ |
| 235 | us | `hungarian-ip-it-technology.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ kártalanítás ¦ INDEMNIFICATION ¦ | ¦ kártalanítás ¦ INDEMNIFICATION (US default) / INDEMNITY (UK) ¦ |
| 236 | us | `hungarian-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ mentesítési kötelezettség ¦ indemnity ¦ | ¦ mentesítési kötelezettség ¦ indemnification (US default) / indemnity (UK) ¦ |
| 237 | us | `hungarian-transport-and-insurance.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ kártérítés ¦ indemnification / compensation ¦ | ¦ kártérítés ¦ indemnification (US default) / indemnity (UK) / compensation ¦ |
| 238 | us | `italian-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ INDENNIZZO ¦ INDEMNIFICATION ¦ | ¦ INDENNIZZO ¦ INDEMNIFICATION (US default) / INDEMNITY (UK) ¦ |
| 239 | us | `italian-finance-banking.md` | Q24 - licence/license whole, the copy's own default first | ¦ licenza ¦ license / authorization (sanctions context) ¦ Sanctions exception permission ¦ | ¦ licenza ¦ license (US default) / licence (UK) / authorization (sanctions context) ¦ Sanctions exception permission ¦ |
| 240 | us | `italian-finance-banking.md` | Q24 - licence/license whole, the copy's own default first | ¦ autorizzazione ¦ license / authorization ¦ Sanctions permission ¦ | ¦ autorizzazione ¦ license (US default) / licence (UK) / authorization ¦ Sanctions permission ¦ |
| 241 | us | `italian-finance-banking.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ allegato ¦ schedule ¦ ISDA agreement schedules and amendments ¦ | ¦ allegato ¦ exhibit (US default) / schedule (UK) ¦ ISDA agreement schedules and amendments ¦ |
| 242 | us | `italian-general-legal.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ apparenza ¦ color / appearance (apparent legal claim) ¦ | ¦ apparenza ¦ color (US default) / colour (UK) / appearance (apparent legal claim) ¦ |
| 243 | us | `italian-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an exhibit in evidence | ¦ produzione documentale ¦ exhibit (document adduced as evidence) ¦ | ¦ produzione documentale ¦ exhibit (both variants; document adduced as evidence) ¦ |
| 244 | us | `italian-general-legal.md` | Q24 - licence/license whole, the copy's own default first | ¦ licenza (esclusiva / non esclusiva) ¦ license (exclusive / non-exclusive) ¦ | ¦ licenza (esclusiva / non esclusiva) ¦ license (US default; exclusive / non-exclusive) / licence (UK) ¦ |
| 245 | us | `italian-general-legal.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ Allegato ¦ Schedule (US/UK) / Annex (EU/international) ¦ | ¦ Allegato ¦ Exhibit (US default) / Schedule (UK; also US) / Annex (EU/international) ¦ |
| 246 | us | `italian-ip-it-technology.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ indennità per violazione IP ¦ indemnity (IP infringement) ¦ Developer indemnity for IP claims ¦ | ¦ indennità per violazione IP ¦ indemnification (US default; IP infringement) / indemnity (UK) ¦ Developer indemnity for IP claims ¦ |
| 247 | us | `italian-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ manleva ¦ indemnity / hold harmless ¦ Obligation to compensate or protect against liability ¦ | ¦ manleva ¦ indemnification (US default) / indemnity (UK) / hold harmless ¦ Obligation to compensate or protect against liability ¦ |
| 248 | us | `italian-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ comparsa di risposta ¦ statement of defense / defense ¦ Defendant's formal response ¦ | ¦ comparsa di risposta ¦ statement of defense / defense (US default) / defence (UK) ¦ Defendant's formal response ¦ |
| 249 | us | `italian-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ eccezione ¦ defense / objection ¦ Response denying liability or raising legal point ¦ | ¦ eccezione ¦ defense (US default) / defence (UK) / objection ¦ Response denying liability or raising legal point ¦ |
| 250 | us | `italian-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ manleva / indennizzo ¦ indemnity ¦ | ¦ manleva / indennizzo ¦ indemnification (US default) / indemnity (UK) ¦ |
| 251 | us | `japanese-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ クロージング調整 ¦ completion (UK) / closing (US) adjustment ¦ | ¦ クロージング調整 ¦ closing adjustment (US default) / completion adjustment (UK) ¦ |
| 252 | us | `japanese-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 補償 ¦ INDEMNIFICATION ¦ | ¦ 補償 ¦ INDEMNIFICATION (US default) / INDEMNITY (UK) ¦ |
| 253 | us | `japanese-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ 電気事業許可 ¦ electricity business licence (UK) / license (US) ¦ | ¦ 電気事業許可 ¦ electricity business license (US default) / electricity business licence (UK) ¦ |
| 254 | us | `japanese-finance-banking.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ 中期社債プログラム (MTN) ¦ medium-term note programme (UK) / program (US) (MTN) ¦ | ¦ 中期社債プログラム (MTN) ¦ medium-term note program (US default) / medium-term note programme (UK) (MTN) ¦ |
| 255 | us | `japanese-general-legal.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 補償 ¦ indemnity / compensation (the obligation to make whole for a loss; distinct from liability in damages for breach) ¦ | ¦ 補償 ¦ indemnification (US default) / indemnity (UK) / compensation (the obligation to make whole for a loss; distinct from liability in damages for breach) ¦ |
| 256 | us | `japanese-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ 節 ¦ Section ¦ | ¦ 節 ¦ Section (both variants) ¦ |
| 257 | us | `japanese-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ 補償 / 免責補償 ¦ indemnity ¦ | ¦ 補償 / 免責補償 ¦ indemnification (US default) / indemnity (UK) ¦ |
| 258 | us | `polish-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ zwolnienie z odpowiedzialności / zabezpieczenie (indemnity) ¦ indemnity ¦ | ¦ zwolnienie z odpowiedzialności / zabezpieczenie (indemnity) ¦ indemnification (US default) / indemnity (UK) ¦ |
| 259 | us | `polish-energy-infrastructure.md` | Q24 - licence/license whole, the copy's own default first | ¦ koncesja ¦ license / concession ¦ | ¦ koncesja ¦ license (US default) / licence (UK) / concession ¦ |
| 260 | us | `polish-general-legal.md` | Q23 - a Polish contract's paragraph is its clause | ¦ paragraf / § ¦ section / paragraph ¦ | ¦ paragraf / § ¦ Section (US default) / Clause (UK) / paragraph (a statute's §) ¦ |
| 261 | us | `polish-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ odpowiedź na pozew ¦ statement of defense / defense ¦ | ¦ odpowiedź na pozew ¦ statement of defense / defense (US default) / defence (UK) ¦ |
| 262 | us | `polish-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ zwolnienie z odpowiedzialności (indemnity) ¦ indemnity ¦ | ¦ zwolnienie z odpowiedzialności (indemnity) ¦ indemnification (US default) / indemnity (UK) ¦ |
| 263 | us | `polish-transport-and-insurance.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ odszkodowanie ¦ indemnity / compensation ¦ | ¦ odszkodowanie ¦ indemnification (US default) / indemnity (UK) / compensation ¦ |
| 264 | us | `portuguese-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ INDEMNIZAÇÃO ¦ INDEMNIFICATION ¦ | ¦ INDEMNIZAÇÃO ¦ INDEMNIFICATION (US default) / INDEMNITY (UK) ¦ |
| 265 | us | `portuguese-energy-infrastructure.md` | class repair - missing marker (Q4 of 2026-12-09) - both forms written out whole, where the marker sat on the head word alone | ¦ programa de trabalhos ¦ programme (UK) / program (US) of works ¦ | ¦ programa de trabalhos ¦ program of works (US default) / programme of works (UK) ¦ |
| 266 | us | `portuguese-energy-infrastructure.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a timetable | ¦ cronograma ¦ schedule / timeline ¦ | ¦ cronograma ¦ schedule (both variants) / timeline ¦ |
| 267 | us | `portuguese-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ artigo ¦ article / section ¦ | ¦ artigo ¦ article / section (both variants) ¦ |
| 268 | us | `portuguese-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ DIREITO DE UTILIZAÇÃO / LICENÇA ¦ RIGHT OF USE / LICENSE ¦ | ¦ DIREITO DE UTILIZAÇÃO / LICENÇA ¦ RIGHT OF USE / LICENSE (US default) / LICENCE (UK) ¦ |
| 269 | us | `portuguese-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ contestação ¦ answer / defense ¦ ¦ | ¦ contestação ¦ answer / defense (US default) / defence (UK) ¦ ¦ |
| 270 | us | `portuguese-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ indemnização ¦ indemnity / damages ¦ ¦ | ¦ indemnização ¦ indemnification (US default) / indemnity (UK) / damages ¦ ¦ |
| 271 | us | `portuguese-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ indemnização / compensação ¦ indemnity / compensation ¦ | ¦ indemnização / compensação ¦ indemnification (US default) / indemnity (UK) / compensation ¦ |
| 272 | us | `portuguese-transport-and-insurance.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an insurer's indemnity | ¦ indemnização / prestação do seguro ¦ indemnity / claim payment ¦ | ¦ indemnização / prestação do seguro ¦ indemnity (both variants) / claim payment ¦ |
| 273 | us | `spanish-corporate-ma-jv.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ INDEMNIZACIÓN ¦ INDEMNIFICATION ¦ | ¦ INDEMNIZACIÓN ¦ INDEMNIFICATION (US default) / INDEMNITY (UK) ¦ |
| 274 | us | `spanish-finance-banking.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ suplemento / anexo ¦ schedule / supplement ¦ | ¦ suplemento / anexo ¦ exhibit (US default) / schedule (UK) / supplement ¦ |
| 275 | us | `spanish-general-legal.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - a statute's section | ¦ Artículo (legislation) ¦ Article / Section ¦ | ¦ Artículo (legislation) ¦ Article / Section (both variants) ¦ |
| 276 | us | `spanish-general-legal.md` | Q9 - UK Schedule against US Exhibit / Schedule | ¦ Anexo ¦ Schedule (US/UK) / Annex (EU/international) ¦ | ¦ Anexo ¦ Exhibit (US default) / Schedule (UK; also US) / Annex (EU/international) ¦ |
| 277 | us | `spanish-ip-it-technology.md` | Q24 - licence/license whole, the copy's own default first | ¦ DERECHO DE USO / LICENCIA ¦ RIGHT OF USE / LICENSE ¦ | ¦ DERECHO DE USO / LICENCIA ¦ RIGHT OF USE / LICENSE (US default) / LICENCE (UK) ¦ |
| 278 | us | `spanish-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) | ¦ contestación a la demanda ¦ answer / defense ¦ ¦ | ¦ contestación a la demanda ¦ answer / defense (US default) / defence (UK) ¦ ¦ |
| 279 | us | `spanish-litigation-settlement.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ indemnización ¦ indemnity / damages ¦ ¦ | ¦ indemnización ¦ indemnification (US default) / indemnity (UK) / damages ¦ ¦ |
| 280 | us | `spanish-ndas-service-agreements.md` | class repair - missing marker (Q4 of 2026-12-09) - the general-legal pairing indemnity (UK) / indemnification (US) | ¦ indemnización ¦ indemnity ¦ | ¦ indemnización ¦ indemnification (US default) / indemnity (UK) ¦ |
| 281 | us | `spanish-transport-and-insurance.md` | Q14 of hop LT - 20.7 - a sense the variant choice does not govern, marked in the row (both variants) - an insurer's indemnity | ¦ indemnización ¦ indemnity / claim payment ¦ | ¦ indemnización ¦ indemnity (both variants) / claim payment ¦ |

---

## 5. The eleven structural observations — keep / change / Step B decision

**Observation 0, found while measuring: charter §4's file-size block describes the US tree** **[M]**.
`skill-docs/` 131 KB = US 131,115 (UK is 128,106); `references/` 447 = US 446,998; `scripts/` 526 = US
525,629; `sub-lexicons/` 2,506 = US 2,506,476. So *"`04-translate.md` is 50 KB"* is the US figure; the UK
file is **47,707**. Immaterial to any conclusion, but it should be corrected, and it is a small worked
example of the thing this project keeps re-learning — a number without its tree is half a number.

| # | observation | verdict | reason |
|---|---|---|---|
| **1** | SKILL.md is 57 KB and always loads | **RE-MOTIVATE, do not cut for context** | Confirmed at 57,269 UK / 57,532 US, 18 H2 + 18 H3 **[M]**. But context is 6.4% of the window at peak (§3.2). The two live reasons to shrink it are **findability** (the Common-Pitfalls catalogue is 32.4% of the file) and **truncation** (it is 1,803 bytes past the observed cut and has no integrity check). Re-motivate; do not delete content on a token argument that the measurement does not support. |
| **2** | `04-translate.md` is 50 KB at the step needing headroom | **CHANGE — but as a consequence of KS1, not as a size exercise** | 47,707 UK / 50,463 US **[M]**. **Rule 3 alone is 8,028 bytes / 121 lines / 16.8% of the file — three times rules 4–14 combined [M]** — and it exists only because extraction cannot compute effective formatting. Fix KS1 and the file shrinks by ~17% as a side effect, with the contradiction (F22) removed rather than reworded. |
| **3** | Step-number gaps in filenames are intentional | **KEEP — confirmed, not a defect** | Prefixes measured as `01, 03, 04, 04b, 05, 06, 08, 10` **[M]**; each names the first step covered. **But note F21: the *packaging* is a live defect** — two files cover two steps each and carry one closing compliance block whose items span both, which forced an untruthful confirmation on D01. That is a packaging question, not a filename question. |
| **4** | 176 of 198 files diverge over ~3,600 lines | **CHANGE — Option C already decided; A3 confirms and re-prices** | **Both of the charter's figures reproduce exactly.** 176 differing files; whole-tree changed lines **1,702 UK + 1,891 US = 3,593** ("~3,600"); and `scripts/` alone **139 + 281 = 420**, which is observation 9's figure **[M]**. See §4 for what converging actually costs — the line count is the *easy* part of the price. |
| **5** | `trading-capital-markets` is a reference domain with no sub-lexicon | **KEEP the asymmetry; it is documented and deliberate** | Verified: it is the **only** reference domain with no sub-lexicon layer, and the only sub-lexicon/reference asymmetry in either direction **[M]**. `03-lexicons-and-segments.md` explains the merge and tells the operator exactly what to read. Revisit only if a capital-markets document ever grades badly on terminology. |
| **6** | Scripts carry self-integrity sentinels; check whether the constraint still exists | **KEEP, and EXTEND — the constraint is live** | 20 of 20 scripts protected and truncation-tested at 50/75/90/99% since rev36 **[C]**; 177 of 198 files unprotected **[M]**; three files per tree past the only observed cut **[M]**. The sentinels are the one part of goal (iv) that works. §3.3. |
| **7** | The two packages are not at the same revision | **CHANGE — confirmed and WIDER than recorded** | `plough` 17 (US) / 0 (UK) confirmed **[M]**. But the gap is not five doublets: `post_process`'s `UK_SPELLING` is 37 vs 60 and `US_SPELLING` 34 vs 91; `quality_check` is missing the same long-tail block; `fix_article_to_clause` is variant-parameterised only in the US tree; `lexicon_compliance`'s calque regex is variant-tolerant only in the US tree; and `SKILL.md`'s swapped-verb sentence is corrected only in the US tree **[M]**. **The UK tree is behind in executable logic, not just in spelling data.** |
| **8** | UK sub-lexicons have lost ~130 dual-variant annotations | **CHANGE — confirmed, but the numbers and the scope both need correcting** | The shortfall is **158** across sub-lexicons and **165** including references **[M]**, and `references/` has *also* diverged, contrary to the observation's text. §4.2. |
| **9** | The 420 changed script lines are almost entirely comment and docstring spelling | **FALSIFIED IN PART — this is the observation that most needs rewriting** | True of **7 of 15** scripts. **3 differ in executable content** and 4 more in user-facing strings **[M]**. The observation's conclusion — *"a single variant-parameterised script set would remove most of the maintenance surface"* — is **right, and the US tree already demonstrates the pattern** in `fix_article_to_clause`. Its premise is wrong; its recommendation survives. *(U1 already flagged this from the string-literal side; A3 extends it to signatures and rule tables.)* |
| **10** | Wouter's hypothesis | **Answered in full at §4** | Confirmed for `SKILL.md`; refuted as a description of the present state everywhere else; the recommendation stands and is strengthened. |
| **11** | Host detection enumerates products, not capabilities | **CHANGE — confirmed verbatim, and it is a doc-only fix** | Step 1a's three signals measured **[M]**: an `<application_details>` block naming "Cowork mode", an `mcp__cowork__*` tool, or `<env>` reporting a workspace folder. All three are branded; Claude Code qualifies only via the third, by accident. The capability the rule actually cares about is *can I write files that persist between steps* — which is what `.validate-state.json` and the 35-cap require. Keep the user-facing warning text verbatim; change only the detection rule. |

---

## 6. The complete 135-row structural map

> **Audit requirement 4.** Every skill finding is either mapped to a structural keystone or explicitly
> recorded as not structural. A row silently absent is the failure this catches.
>
> **The arithmetic: 135 skill findings = 128 mapped to structure + 7 explicitly non-structural.**
> *(135 = 126 clustered + 9 single-instance, re-derived row by row from the register **[M]**. The six
> rows A3 itself produced — C21, F34, L6, V1, W1, W2 — are included and mapped like any other.)*

**Primary keystone per row.** Where a row has a secondary, it is given in brackets. "Primary" means the
keystone whose fix would close the row; a secondary would only mitigate it.

| cluster | rows | primary keystone | notes |
|---|---|---|---|
| **A — content** (7) | A1, A2, A3, A6, A8, A9, A16 | **KS2** | A3 also has a KS1 face — tab characters are a positional device. **A5 was moved out of this group during the audit: see §1.1** |
| **A — format** (10) | A4, A5, A7, A10, A11, A12, A13, A14, A17, A18 | **KS1** | A13's cause is the *two-path* architecture (TC vs non-TC), which KS1 must unify or explicitly keep. A5 is A18's mechanism with `rFonts` (§1.1) |
| **A — exception** (1) | A15 | **KS5** | no compliant lever existed to repair B3's damage; the cost was a destroyed tracked change |
| **B** (8) | B1–B8 | **KS6** | B5, B6 also KS5 (a script silently overrides a lexicon instruction) |
| **C — gate substrate** (14) | C1, C2, C3, C4, C6, C8, C9, C10, C11, C12, C14, C15, C18, **C21** | **KS3** | C9 is also cluster S's mechanism; C11 is also KS5 (the false claim lives in SKILL.md). *M1, a single-instance row, shares this cause and is counted below* |
| **C — apply behaviour** (3) | C16, C17, C19 | **KS2** | C19 is `repack_docx.py`'s part list rather than apply's, same contract |
| **C — data contract** (2) | C13, C20 | **KS1** | neither check is buildable without KS1's computation |
| **C — instruction** (2) | C5, C7 | **KS5** | C5 is a described gate that does not exist; C7 is a conditional-vs-unconditional collision |
| **D** (6) | D1, D2, D3, D4, D5, D6 | **KS1** (layout face) | D3 and D4 additionally need **KS5**'s disclosure channel; there is no compliant repair for D1/D4/D5 today |
| **E — furniture** (4) | E7, E8, E9, E12 | **KS4** | |
| **E — coverage** (5) | E1, E2, E3, E6, E11 | **KS4** | closed by a term→file index or an instructed pre-translation grep |
| **E — conflict** (2) | E5, E10 | **KS5** | same-layer and reference-vs-reference precedence, both unstated |
| **E — silent negative** (1) | E4 | **KS3** | `translate_numbering` exits 0 with "Writing unchanged" on a covered language |
| **F — instruction substrate** (24) | F1, F2, F3, F4, F5, F6, F8, F9, F10, F11, F12, F14, F15, F18, F20, F21, F23, F28, F29, F30, F31, F32, F33, **F34** | **KS5** | F29 also KS6; F31 also KS4 (the 221-entry map is a lexicon in `scripts/`); F18 also KS1 (the run-offset inconsistency) |
| **F — extraction-caused** (4) | F7, F13, F19, F22 | **KS1** | these exist *only* because extraction cannot compute effective formatting; KS1 deletes them rather than rewording them |
| **F — apply behaviour** (2) | F16, F27 | **KS2** | `en.strip()` and the Step 4c offset desync |
| **F — content gap** (1) | F17 | **KS4** | numeric locale: a universal convention with no home in the lexicon layer |
| **G** (9) | G1–G9 | **KS3** | every row is a validator-scoping defect; G6 is the meta-observation that two validators produced 9 warnings and 0 true findings on one document |
| **H** (3) | H1, H2, H3 | **KS5** (mode) | H3 states it: source==target is an input class wanting its own mode |
| **J** (1) | J1 | **KS3** | the settled fix is a pre-repack scrub, i.e. a gate |
| **K** (2) | K1, K2 *(register ids)* | **KS5** | the cheapest fix in the project |
| **L — detector** (2) | L2, L3 | **KS1** (data contract) | detection exists only because the JSON cannot declare a role or a range |
| **L — audit / mode / order** (4) | L1, L4, L5, **L6** | L1, L4 → **KS3**; L5 → **KS5** (mode) | L4 is a missing Step 7 check; L1 is two mandatory steps that are mutually incompatible |
| **S** (3) | S1, S2, S3 | **KS3** | a check that guesses the language, guesses wrong, and prints CLEAN; the "declare it once" fix has the same shape as L's |
| **single-instance** (8 of 9) | R1 → **KS5**; M1 → **KS3**; N1 → **KS2**; O1 → **KS1**; U1 and **V1** → **§4** (variant convergence); **W1** and **W2** → **goal (iv)**, distribution rather than pipeline | | R1: the skill says what language metadata must NOT appear and never says what SHOULD. M1's surviving half is the *structural blindness* — three mechanisms all baselining on the converted file. **Q1 is the sixth and is non-structural** |

**Explicitly NON-structural — 7 rows, and why:**

| row | why it is not structural |
|---|---|
| **T1** | a measurement of what a multi-document session degrades. Its *content* (three unrepaired defects) is already mapped via A16, B1, B7, C19 |
| **T2** | technique bleed — an operator-behaviour observation |
| **T3** | attention density falling across a session — operator behaviour |
| **T4** | one instance of state contamination, self-reported and harmless |
| **T5** | five refutations of predicted batch effects — evidence about the *method*, not the skill |
| **T6** | an analytical conclusion (*fix the defects and batch position stops mattering*), not a defect |
| **Q1** | the installed Cowork build is the lawve.ai build; 4 metadata lines, no behavioural difference. A **distribution** fact, and it belongs to phase 5's packaging work rather than to the pipeline's structure |

**The arithmetic, group by group, so it can be checked rather than trusted:**
A 18 (7 + 10 + 1) · B 8 · **C 21** (13 + 3 + 2 + 2 + **C21**) · D 6 · E 12 (4 + 5 + 2 + 1) ·
**F 31** (23 + 4 + 2 + 1 + **F34**) · G 9 · H 3 · J 1 · K 2 · **L 6** (2 + 3 + **L6**) · S 3 ·
**single-instance 8** = **128 structural**.
T1–T6 and Q1 = **7 non-structural**. **128 + 7 = 135. Reconciled.**

**By keystone, primary only so every row is counted exactly once:**

| keystone | rows | made up of |
|---|---|---|
| **KS5** — instruction substrate | **36** | F-instruction 23 · **F34** · H 3 · C5/C7 2 · E5/E10 2 · K 2 · A15 1 · L5 1 · R1 1 |
| **KS3** — gate substrate | **32** | C-gate 13 · **C21** · G 9 · S 3 · L1/L4 2 · **L6** · E4 1 · J1 1 · M1 1 |
| **KS1** — form as effects | **25** | A-format 10 · D 6 · F7/F13/F19/F22 4 · C13/C20 2 · L2/L3 2 · O1 1 |
| **KS2** — apply's structural contract | **13** | A-content 7 · C16/C17/C19 3 · F16/F27 2 · N1 1 |
| **KS4** — the furniture dimension | **10** | E-furniture 4 · E-coverage 5 · F17 1 |
| **KS6** — `post_process`'s authority | **8** | B1–B8 |
| *(§4 — the variant question, not a keystone)* | **2** | U1 · V1 |
| *(goal (iv) — distribution, not a keystone)* | **2** | W1 · W2 |
| **total** | **128** | |

*Several rows have a defensible second home and Step B may move them; the ordering is not sensitive to
one or two moves.*

**One consequence of the map worth stating on its own.** **KS5 is the largest single group at 36 rows and
also the cheapest per row** — most of it is one-line edits — while **KS1, the most ambitious change in the
project, carries 25.** **The cluster letters organise the register by where the defect was SEEN; the
keystones organise it by where the FIX goes, and the two orderings do not agree.** Cluster F is one
keystone and a bit; cluster C is four different keystones; cluster A is three. That mismatch is the
practical output of this section for Step B, and it is why the branch list must be derived from the
keystones rather than from the cluster letters.

---

## 7. New findings this analysis produced — WRITTEN INTO THE REGISTER

> **Status: APPLIED 2026-07-31, on Wouter's approval.** A3's first draft parked these outside the register
> on the ground that A3's remit was to reorganise rather than add. Wouter's decision was that a finding not
> in the register is a finding that will be lost, and that is plainly right. **All six are now rows, U1 has
> its fourth instance, and the register's counts have been re-derived: 129 → 135 skill findings, 166 → 172
> total rows.** Validator: PASS, 0 failures, 0 warnings.
>
> **To be explicit about provenance, because Wouter asked: these are NOT his review findings.** They were
> produced by A3 itself, by running scripts over the two published rev44 trees in this session. His review
> findings were folded in earlier and are already rows (E7–E12, D4, D5, D6, C20, A18, F33, H3, U1). Every
> row below carries origin **`code`** — a new origin token meaning *read directly out of the published
> trees, with no document involved* — so the two can never be confused again.

**The draft ids collided and were renumbered.** My working labels were N1–N7, and **`N1` is already a
register row** (extraction descends into `w:smartTag`; application does not). Caught by the check that
every new id is new, before writing. Final placement, each in the cluster whose root cause it shares:

| draft | final id | where | why there |
|---|---|---|---|
| N1 | **U1**, fourth instance | single-instance | same root cause as U1's other three: a variant-specific rendering hardcoded with no marker. First one in a **function signature** rather than a string |
| N2 | **V1** | single-instance | the UK tree is behind in executable logic — charter observation 7's class, which had no register row at all |
| N3 | **C21** | cluster C | it is a hole in a **gate**, and it compounds C11's hole in the same rule |
| N4 | **F34** | cluster F | a wrong instruction in the always-loaded file |
| N5 | **W1** | single-instance | goal (iv): the size threshold |
| N6 | **W2** | single-instance | goal (iv): sentinel coverage. Kept separate from W1 because they are two different pieces of work |
| N7 | **L6** | cluster L | it is a second consumer of cluster L's detector |

| id | finding | sev |
|---|---|---|
| **U1** *(4th instance)* | `fix_article_to_clause` is variant-parameterised in the US tree and **hardcoded to "Clause" in the UK tree**, so a UK-package run following SKILL.md's own documented US-English switch gets US spelling and **UK cross-references**. First instance in executable logic, and the first reachable through the skill's own instructions rather than through a lexicon row. **[M]** | MED |
| **V1** | The UK tree is behind in **executable logic, not only spelling data**: `UK_SPELLING` 37 rules vs 60, `US_SPELLING` 34 vs 91, `quality_check` missing the matching long-tail block. **The default variant runs the smaller tables in both directions.** Falsifies charter observation 9's premise; its recommendation survives. **[M]** | MED |
| **C21** | `lexicon_compliance.py`'s calque BLOCK regex is `applicant organi**s**ation:` in the UK tree and `applicant organi[sz]ation:` in the US tree — **the UK gate cannot catch the US spelling of a phrase it blocks.** Two independent holes in one rule: coverage (C11) and variant (this). **[M]** | MED |
| **F34** | `SKILL.md` in the UK tree has **the two verbs swapped** in the jurisdiction-specific-terms rule, corrected in the US tree. A *semantic* error a blanket spelling conversion cannot have produced, in the always-loaded file, in the default variant. **[M]** | LOW |
| **W1** | The install-size discipline has measured against **the wrong threshold since rev30**. Only observed cut: byte **55,466**. **Three files per tree are past it**; zero are near 126,865. `apply_translations_textmatch.py` is **4,097 bytes above the size rev29 trimmed it to for exactly this reason**. **[M]** | HIGH |
| **W2** | **177 of 198 files carry no integrity sentinel** — 89.4% of files, 85.4% of bytes, including `SKILL.md`. Detection did not degrade; it was **never extended past `scripts/`**. **[M]** | HIGH |
| **L6** | `validate_en_runs.py` **returns PASS whenever the definitions detector finds nothing**, so each of cluster L's four documented false negatives silently disabled the pipeline's only formatting gate. One detector, two consumers, both silent. **[M]** | HIGH |

**Corrections to existing rows — APPLIED**, wording only, no change to counts:

| row | correction |
|---|---|
| **F31(c)** | the phrase map is **nine** languages, not eight: HU 43, IT 25, FR 23, ES 22, PT 22, NL 22, PL 22, DE 21, FI 21 = **221** entries **[M]**. The 221 was exact. |
| **F23** | ground truth is **five** auto-invoked validators; `04b-translate-gates.md` is the only one of the three passages that is right, and **both wrong ones are in the always-loaded file** **[M]**. |
| **A10** | `en_runs` is not wholly inert on a tracked-change paragraph — it is read for **exactly one boolean** (`skip_bold_override`) and never for placement **[M]**. |
| **cluster A header** | the *"one fix closes them: carry a whitelist of properties **and** children from the matched source run"* sentence is **retired in place** — quoted, then corrected, so the record of what it used to say survives. There is no "matched source run"; it is two fixes in two files. |

**Corrections to `CLAUDE.md` — ALL APPLIED:**

| where | what changed |
|---|---|
| §4 file listing | replaced with **both trees' exact byte counts**, re-measured per file. The old figures were the US tree's throughout — so *"`04-translate.md` is 50 KB"* was the US file; **UK is 47,707**. A pointer to W1 added beneath. |
| §4 observation 8 | "roughly 130" → **158** across sub-lexicons, **165** whole-tree; and the claim that `references/` had *not* eroded is corrected — it has, in both directions. |
| §4 observation 9 | marked **falsified in part**, with the AST result (7 of 15 comments-only, 3 in executable content) and the two concrete cases; **its recommendation kept and strengthened.** |
| the validator note near the top | expected output is now **PASS with 0 warnings** *(applied earlier, before Wouter's approval, because left uncorrected it would have told the next session to distrust a clean run)*. |
| §2 Phase 2 status | **still NOT applied.** Wouter: *"it is not done"* until the deep audit and his review are complete. |

## 8. The register — reorganisation performed, and the split decision

### 8.1 The reorganisation: done, and proved

**Two defects, the second unrecorded and found by measurement rather than reading:**

1. **A15, A16, A17 and A18 are cluster A findings whose rows sat below the Cluster B table.** The
   validator warned about it on every run; the register itself declined to fix it, calling a cut-and-paste
   of that size *"a worse risk than a signpost"*.
2. **Both that block and the C19/C20/C17/C18/C14/C15/C16 block were separated from their table's header
   row by a BLANK LINE.** In GitHub-flavoured Markdown a blank line ends a table, and a pipe-delimited
   block with no delimiter row is not a table at all. **Eleven of the register's 166 rows were rendering
   as literal pipe-delimited paragraph text** **[M]** — including C18, which cluster T promotes to the
   highest-value single item in the register.

**The move was proved content-preserving, not reviewed for it** — the brief's condition, met at a stricter
standard than it asked for:

| check | required | result |
|---|---|---|
| identical **set** of finding ids | yes | **166 = 166, identical set** |
| identical **row count** | yes | **166 → 166** |
| identical SHA-256 of each row's **finding-cell** text | yes | **identical for all 166** |
| identical SHA-256 of each row's **FULL line** | *stricter than required* | **identical for all 166** |
| every non-row line edit accounted for against a declared list | *stricter than required* | **no unexpected edits** |
| validator before | PASS, 0 failures, 1 warning | as expected |
| **validator after** | **the A15–A18 warning should disappear** | **PASS, 0 failures, 0 warnings** ✔ |

Script: `temp/a3_reorg_register.py` (dry-run by default; refuses to write if any check fails). A pre-edit
copy is at `temp/REGISTER-findings.md.pre-a3-backup`.

**The rendering defect also produced a check worth keeping, and it was validated in both directions** — the
project's own rule for heuristics. `temp/a3_md_tables.py` asserts that every Markdown table row is
contiguous with a header and delimiter and carries the header's column count. Against the pre-edit backup it
reports **11 orphan rows**, naming exactly the eleven; against all three committable files today it reports
**0 orphans, 0 width mismatches across 55 tables**. **Candidate for the future `tools/`** — the register's
validator checks what the rows *say* and had no opinion on whether they *render*, and this is the second
time in the project that a defect hid in the gap between two checks.

**Placement, with a reason for each** rather than a bulk append:

- **A16** with the other CRITICAL rows, after A2.
- **A18** immediately after A14 — A14's own first sentence says "READ WITH A18".
- **A17** immediately after A12 — A12 says "See A17", and A17 is A12's `w:rStyle` case.
- **A15** at the end of the HIGH block, after A10 — it records the *cost of repairing* another row's damage
  rather than a mechanism of its own.

Two short dated notes were added (one under each table) recording what moved and why, and the
audit-history line that asserted the misplacement now records that it was fixed. Nothing was deleted except
the navigation warning the move made false.

### 8.2 The split — refused, with reasons

The brief made the split conditional: *"only if `audit_register.py` still works across the split. If the
split would break the validator, do not split."*

**It would break it, in three of its six checks** **[M]**:

- **Check 3, dangling cross-references**, scans the whole file for id-shaped tokens and requires each to
  resolve to a row in the same string. The register is dense with cross-cluster references — A12↔A17,
  C20→A12/A17/F7, T6→A16/B1/B7/C19, E9→A7/B1, L4→L2/L3. Split it and every one of those is reported as
  dangling.
- **Check 2** compares the Clusters table against the rows that exist; **check 4** reconciles the Coverage
  header against a row-by-row count across clusters, positives *and* the instrument table. Both need the
  whole corpus in one string.

Concatenating the parts before validating is a two-line change — but it makes the `ln` line numbers in every
failure message meaningless across the join, and those messages are how the validator's failures get found.
**And the validator is one of the seven publishable-clean private tools; changing it is code, and A3
produces none.**

**The merits argue the same way.** The premise of the split is context cost: **251,262 bytes ≈ 62,800
tokens, 6.3% of the window** **[M]** — the same measurement that says the *skill's* context load is a
non-issue says this is one too. Against that, the register's value is precisely that a cross-cluster
reference resolves in one place, and §6 shows that the most useful re-grouping of the register cuts
*across* cluster boundaries, which a file split would freeze in the wrong dimension.

**Decision: DO NOT SPLIT.** Improve navigability instead, which is free and keeps the validator whole —
which is what §8.1 did. If a future session finds the file genuinely unreadable, the right move is a
generated index at the top, not a split.

---

## 9. THE A3 AUDIT GATE

> Wouter, 2026-07-31: *"triple check, do a deep audit and verify your summary … I REALLY don't want it to
> contain errors or omissions."* The gate exists because the same request during the document review found
> errors **every time it was made**. An audit that reports nothing found should be treated as evidence the
> audit was too shallow.

**All six requirements were run three times: on the first draft (items 1-12), as the deep verification
Wouter asked for after the fixes (items 13-17), and again over the two sections added in answer to his
questions on efficiency, redundancy and runtime (items 18-21). The audit now runs 108 independent
re-derivations and changed twenty-two things, twelve of them errors of my own.**

### Requirement 1 — RE-MEASURE, DO NOT RE-READ

Every numeric claim was derived by a script written fresh in this session, run over the two unpacked rev44
archives, never taken from `CLAUDE.md`, the register, or a changelog summary. Scripts: `temp/a3_unpack.py`,
`a3_measure_tree.py`, `a3_divergence.py`, `a3_unexplained.py`, `a3_sections.py`, `a3_context_inventory.py`,
`a3_truncation.py`, `a3_verify_claims.py`, `a3_reorg_register.py`, `a3_md_tables.py`.

**What re-measuring changed:**

- **Charter observation 8's "roughly 130" is 158** (165 including references). Re-reading would never have
  caught it — the charter's own three figures sum to 158.
- **Charter observation 9 is falsified in part.** The AST test found 3 scripts differing in executable
  content where the observation says "almost entirely comment and docstring spelling".
- **The install cap.** Re-reading the charter would have confirmed 126,865 and moved on. Re-measuring the
  changelogs found 55,466 as the only observed figure and three files past it.
- **Charter §4's sizes are the US tree's.** Only a two-tree measurement shows this.
- **F31c is nine languages, not eight.**

### Requirement 2 — CHECK EVERY CITATION AGAINST THE FILE IT CITES

`temp/a3_verify_claims.py` runs thirteen mechanical citation checks. **First run: 10 pass, 3 fail. All three
failures were MY tests being imprecise, not the register being wrong — and I record that rather than
quietly fixing the tests:**

| check | first result | resolution |
|---|---|---|
| F31c's 221-entry map | FAIL — counted 230 | my count included `LANGUAGE_MAPS`, the 9-entry index. 230 − 9 = **221 exactly.** The register is right; **but the map is nine languages, not eight** |
| the seven-item whitelist | FAIL — counted 8 | my regex captured `{W}type` from `child.get(f'{W}type','')`. The tags are **7** as the register says |
| `en_runs` reads only bold/italic | FAIL — found 6 keys | my regex matched `en_seg.get(...)` in the tracked-changes path, a different variable. From an **`en_runs`** span, apply reads exactly `start`, `end`, `bold`, `italic` — the register is right |

**Ten claims verified first time**, including the ones A3's keystone rests on: extraction reads no
`rStyle`/`highlight`/`smallCaps`/`vertAlign`/`shd`/`strike`; extraction *does* emit `underline`/`font`/
`sz`/`color`; `get_default_rpr_et`'s test sits inside the loop; apply contains no coverage check (C5);
`Done at` appears nowhere in the tree (E7); the section symbol appears in none of SKILL.md or the eight step
docs (E8); 154 = 11 × 14; `trading-capital-markets` is the only asymmetric domain; the step-doc prefixes.

**Two citations I chased to the file rather than trusting a summary, because the review's worst error was
exactly that:** rule 3's self-admission (*"the extract reads run-level only and cannot distinguish 'silent'
from 'explicitly false'"* — verified in `04-translate.md`), and `make_run_et`'s off-flag comment (verified
in `apply_translations_textmatch.py`).

### Requirement 3 — AUDIT THE BOOKKEEPING SEPARATELY FROM THE PROSE

Counts, id sets, ranges and every *"N of M"* were checked as their own pass, and this is where the errors
clustered during the review.

- Register rows re-derived by script: **166 = 123 clustered + 6 single-instance + 26 positives + 11
  instrument** — matches the Coverage header and the validator **[M]**.
- **129 skill findings** re-derived independently as 123 + 6 **[M]**.
- Cluster row counts re-derived: A 18, B 8, C 20, D 6, E 12, F 30, G 9, H 3, J 1, K 2, L 5, S 3, T 6 = 123.
- The F-cluster's `F1–F23, F27–F33` = 23 + 7 = **30** ✔ (F24–F26 declared unallocated).
- **Divergence line counts, re-checked against my own table rather than against my summary of it:**
  `scripts/` alone is **139 UK + 281 US = 420** — the charter's "420 changed lines across 15 scripts" —
  and the whole tree is **1,702 + 1,891 = 3,593**, the charter's "~3,600 lines" of observation 4. **Both
  charter figures reproduce exactly.** An earlier draft of §5 called the 3,600 unreproducible and
  attributed the 420 to the whole tree; both statements were mine, both were wrong, and §4.1 and §5 are
  corrected. *This is the clearest instance in this session of why the gate exists: the measurement was
  right in the table and wrong in the sentence about the table.*
- The 122 + 7 = 129 structural map reconciles.

### Requirement 4 — HUNT OMISSIONS, NOT ONLY ERRORS

§6 walks all 129 rows. **122 mapped to a keystone, 7 explicitly recorded as non-structural, 122 + 7 = 129.**
Building that table is what surfaced three things prose review had not:

- **L6** (drafted as N7) — the L-detector/`validate_en_runs` coupling. It appeared in no row because it sits *between* two
  clusters.
- **cluster D belongs with cluster A's formatting half**, under one principle (form preserved as counts,
  not as effects) — which no cluster-ordered reading makes visible.
- **KS5 is the largest group by row count (~38) and the cheapest per row**, which the cluster ordering hides
  because those rows are spread across F, C, E, H, K, L, A and D.

### Requirement 5 — STATE CONFIDENCE PER CLAIM

The **[M] / [C] / [I] / [P]** markers are used throughout. The claims that matter most and are **inferred,
not measured**, are flagged again here so they cannot be read as measurements:

1. **That fixing KS1 closes A4/A7/A10–A14/A17/A18.** The shared cause is measured; the closure is inferred.
   No modified build has been run.
2. **That a wider property whitelist would make A18 worse.** A direct reading of the copy-template
   mechanism, which is measured — but not demonstrated on a modified build. **[I]** This is the single most
   consequential inference in the document and Step B should test it before relying on it. The test is
   cheap: widen the whitelist on a fixture with a mixed-state paragraph and render.
3. **That the explicit off-flags exist *because* extraction cannot resolve the cascade.** The comment and
   the absence are both measured; the causal "because" is my reading of the author's intent.
4. **That the two truncation figures describe one phenomenon at different sizes.** Consistent with rev27's
   "content-deterministic" wording and with the comment inside `extract_paragraphs.py`, but the mechanism is
   in Cowork's install pipeline and outside anything this project can measure.
5. **That converging the trees is safe.** Criterion 15's twelve 10s were measured *with the trees still
   hardcoded*, so they do not settle it; U1's shipped instance argues hardcoding did not protect. Both are
   evidence; neither is proof.

### Requirement 6 — RUN BOTH CONFIDENTIALITY CONTROLS AND THE VALIDATOR

Run at the end of the session over both committable files and this document. Results in §9.1.

### 9.1 What the first pass changed — the honest list

| # | what the audit changed | how it was found |
|---|---|---|
| 1 | **Observation 4's line count restored.** An earlier draft said the "~3,600 lines" figure was not reproducible; the bookkeeping pass found 1,702 + 1,891 = **3,593**, and that the 420 belongs to `scripts/` exactly as the charter says. **Both charter figures are correct and my first reading was wrong.** | requirement 3 |
| 2 | **F31c's language count corrected** from eight to nine | requirement 2 |
| 3 | **Three of my own citation tests were wrong**, not the register (§9, requirement 2) | requirement 2 |
| 4 | **L6 added** (drafted as N7) — the L-detector coupling, invisible to any cluster-ordered reading | requirement 4 |
| 5 | **Cluster D re-mapped** to KS1's second face rather than left as its own unexplained cluster | requirement 4 |
| 6 | **A10 refined** — one boolean, not wholly inert | requirement 2 |
| 7 | **F23 sharpened** — five validators, and the step doc is the only correct passage | requirement 2 |
| 8 | **Charter §4's sizes identified as the US tree's** | requirement 1 |
| 9 | **`CLAUDE.md`'s validator-expectation line updated** so a clean run is not read as a broken validator | requirement 6 |
| 10 | **The by-keystone totals were wrong in my first draft** — I wrote them as approximations (KS5 ≈ 38, KS4 ≈ 11, KS6 ≈ 9) and they summed to 134 against a structural total of 122. Re-derived row by row: **KS5 35, KS3 30, KS1 25, KS2 13, KS4 10, KS6 8, U1 1 = 122.** The *ordering* was right and the arithmetic was not — which is exactly the class of error the bookkeeping pass exists for, and it is the second time in this session that a correct measurement was spoiled by the sentence summarising it | requirement 3 |
| 11 | **M1 was double-counted** — listed under cluster C for cause *and* under single-instance. Corrected; C is 20 rows and M1 is counted once, with single-instance | requirement 3 |
| 12 | **A5 was mapped to the wrong keystone.** I had followed the charter's grouping of A5 with A6 as "re-concentration into one run". Walking the code path shows A5 is the *template-selection* mechanism — A18's, with `rFonts` — and therefore KS1, not KS2. **It is the earliest recorded instance of A18 and nobody had connected it.** KS1 25, KS2 13 | requirement 3 |

### 9.2 The second pass — the deep audit Wouter asked for after the fixes

> Wouter, 2026-07-31, on approving the seven findings and the corrections: *"After these fixes we need a
> very deep audit and verification."*

**`temp/a3_deep_audit.py` re-derives every number this document asserts, from scratch.** It imports none
of the A3 measurement scripts, so a shared bug in those cannot survive into the check, and where a second
counting method exists it uses the other one. It then confirms that the A3 document, the register and
`CLAUDE.md` each *state* the value it measured — a claim that is right in a script and absent from the
prose is still a defect, and that is precisely how items 1 and 10 got in.

**Result: 108 checks, 0 failures.** Covering: both trees' file counts and byte totals; every per-directory
and per-file size quoted anywhere; the byte-identical file counts; all twelve variant-marker counts and
the two shortfall figures; both spelling-table lengths in both trees; the `plough` counts;
`fix_article_to_clause`'s signature in both trees; the calque regex in both trees; the swapped-verb
sentence in both trees; both truncation thresholds and the three over-size files; sentinel coverage in
files and in bytes; the Step-4 context peak in bytes, tokens and share-of-window; rule 3's size in three
units; the Common-Pitfalls share; the phrase map's nine maps and 221 entries; the register's full
arithmetic and every new id; that every register id A3 cites exists; that the renumbered draft labels
survive nowhere except the renumbering table; the register validator; the Markdown-table renderer; and
the 93-pattern leakage scan over all three files.

**The deep audit found five more things, and four of them were bugs in its own tests** — recorded because
a verifier whose failures are all its own is a verifier that has not been calibrated:

| # | what the deep audit changed | |
|---|---|---|
| 13 | **The draft ids N1–N7 collided with an existing register row.** `N1` is already *"extraction descends into `w:smartTag`; application does not"*. Caught by the pre-write assertion that every new id is new, **before** anything was written. Renumbered to C21, F34, L6, V1, W1, W2 and U1's fourth instance | real |
| 14 | **I wrote seven per-file US byte counts into `CLAUDE.md` that I had never measured.** I had measured the `skill-docs/` *total* and `04-translate.md`; the other seven step-doc figures were plausible numbers I supplied to fill a column. Caught within the same minute, measured, and replaced. **This is the worst thing either audit found, it is exactly what the gate exists for, and it is worth stating as a rule: a table with an empty cell is safer than a table with a guessed one** | real |
| 15 | `extract_paragraphs.py` is **27,154 UK / 27,153 US**; A3 and register row W1 gave one figure with no tree | real |
| 16 | **Three stale references to draft label `N7`** survived the renumbering to L6. Now caught by a standing check that draft labels appear only in the renumbering table | real |
| 17 | Four of the deep audit's own assertions were wrong before any of the above were found — a US size compared against the UK figure, two quoted fragments that did not match the prose, and an exclusion list clobbered by a duplicated line. **All four were my tests, not the documents**, exactly as in requirement 2's first pass | test bug |
| 18 | **"Four independent word tokenisers" in my first draft of §3.5 was 1.** The 4 came from a regex that did not survive shell escaping into the script. **The real figure is a POSITIVE** — C1, the master cause of the whole gate cluster, has exactly one implementation and therefore a one-place fix | real |
| 19 | **The §3.5 capability counts moved between 7/6/4/4/2 and 4/4/3/2/1 depending on the pattern**, because a grep over source counts a mechanism wherever a *message* describes it — `validate_en_runs` "reads bold" only because its BLOCK banner quotes `<w:b w:val="0"/>`. Re-measured with all string literals stripped and re-anchored on **run-measured** evidence (S1) wherever a real run supplies it | real |
| 20 | **"24.6 minutes fixed" is 24.5 when refitted from the published rounded table.** I was quoting a second decimal that the data does not support; the figure to carry is **"about 25 minutes"** | real |
| 22 | **Adding items 18-21 to this very table orphaned four rows** — a blank line between row 17 and row 18, which in GitHub-flavoured Markdown ends the table. **The identical defect §10.1 records fixing in the register, committed by me into the audit log about the register, three sections later.** Caught by `a3_md_tables.py`, the check that defect produced. *The lesson is not "be careful": it is that the check earns its place in `tools/`, because prose review does not see this and I had just written a paragraph about it* | real |
| 21 | **The timing script disagreed with the project's own analyser on all twelve documents** before it was aligned to it — wrong interruption threshold (120 s against 300 s), wrong attribution direction (forward, which the analyser's own comment explains is wrong), and `epoch` used unconditionally, silently dropping 30 of one log's 151 records. **All twelve ACTIVE figures now reproduce the analyser to the decimal**, which is what makes the decomposition usable | real |

**An audit that found nothing would have been too shallow.** Across three passes this one found **twelve
errors of my own** (items 1, 3, 10, 11, 12, 14, 15, 18, 19, 20, 21, 22), **two register corrections** (items
2, 6), **one register sharpening** (item 7), **two findings that only the row-by-row walk could produce**
(items 4, 12), **one charter correction** (item 8), and **one id collision caught before it was written**
(item 13). **Items 18-21 all come from the two sections added after Wouter's questions, which is the
expected pattern: the newest prose is the least audited prose.**

**Three patterns in my own errors are worth banking.** Items 1 and 10: **the measurement was right in the
table and wrong in the sentence about the table** — the *re-measure, do not re-read* rule turned on prose
rather than on data. Items 5 and 12: **I inherited a grouping from the charter instead of deriving it from
the code** — cluster D looked like its own cluster because the register files it that way, and A5 looked
like A6's sibling because the charter says so. And item 14, the new one and the worst: **under pressure to
complete a table, I produced numbers of the right shape instead of leaving the cell empty.** None of the
three would have been caught by reading more carefully; all three were caught by re-deriving.

---

## 10. What Step B inherits

1. **Six keystones, priced, with their overlaps and the one hard dependency** (§2).
2. **A definite answer on extraction** — yes for the formatting half, no for the content half, and a
   specific, testable reason why the indicative branch 2 would regress A18 (§1).
3. **A re-motivated file-size strand** — not tokens, but findability and truncation, with the truncation
   threshold corrected (§3.1–§3.3).
3a. **A decomposition of the runtime** — 25 minutes fixed, 2.4 seconds a paragraph, 43% translation and
   57% machinery — and the conclusion that **fixing the register is the efficiency work** (§3.4).
3b. **A measurement of over-engineering** — five capabilities, twenty-three implementations, no shared
   library — and the three popular suspicions that are wrong (§3.5).
4. **A settled reading of the variant question** — converge, but budget for editorial adjudication rather
   than a merge, and extend the parity check to script signatures (§4).
5. **A register that renders, validates clean, reads in cluster order, and now explains its own letters**
   (§8, and the plain-English key at the front of both files).
6. **Six new register rows plus U1's fourth instance, written in and audited** — C21, F34, L6, V1, W1,
   W2 (§7). The register is 172 rows / 135 skill findings, validator clean.

**One thing A3 deliberately did not do, and Step B should not read the omission as an oversight:** it did
not rank the keystones. Severity ranks KS2 first, verifiability ranks KS3 first, ambition ranks KS1 first, and
Wouter's own review ranks KS4 first. Those are four different questions and the answer is his.

---

## 11. The A1/A2 run record — RELOCATED FROM `CLAUDE.md` SECTION 2.5, 2026-08-24

**This section owns the A2 grade baselines, and nothing else did.** It arrived here in phase 3b
step 5: the charter carried it as *"the numbers to quote"*, but a 31-row measurement read only when a
claim is disputed is evidence, and the charter's own rule forbids it holding a summary of evidence.
**Checked before the move: neither this document nor `REGISTER-findings.md` held it** — the register's
origin classes are A4 27, WvdB 10, code 10 and **A3 just 1**, so the two documents are largely
independent sources rather than one derived from the other. **A3 was chosen because it already owns the
measurements** *(section 3 derives the runtime formula from exactly these runs)*, **because it is
evidence and therefore uncapped**, and **because it is the least-read of the three — which is correct
for a baseline you consult rather than follow.** `PLAN-2-step-b.md` was rejected: it is a PLAN file
already 3,447 lines against a declared cap of 400, and its overage trigger is its evidence being SPENT.

**The text below is byte-identical to what the charter held.** Moved by script, asserted, not retyped.
**The measured performance record — the never-regress baseline, and the thing every later run is compared
against:**

| doc | document | var | **grade (v3)** | ACTIVE | script / model | cmds | gates | re-runs | batches |
|---|---|---|---|---|---|---|---|---|---|
| D03 | Agreement (Norwegian) — **no sub-lexicon** | UK | **9.3** | 33.1 min | 1% / 99% | 56 | 1 | 41 | 26,18,18 |
| D01 | Power of Attorney (Hungarian) — batch pos 1 | UK | **9.2** | 20.6 min | 0% / 100% | 29 | 0 | 15 | 17 |
| D09 | Document (Hungarian) — most tables | UK | **9.1** | 27.3 min | 0% / 100% | 41 | 1 | 27 | 29,33 |
| D10 | Guarantee (Polish) — batch pos 2 | UK | **9.1** | 17.8 min | 0% / 100% | 37 | 0 | 23 | 20,18 |
| D04 | Contract (Spanish) — heaviest tracked changes | US | **9.0** | 33.2 min | 1% / 99% | 75 | 1 | 60 | 31,34 |
| D11 | MOU (Japanese) — only non-Latin | UK | **8.8** | 25.6 min | 0% / 100% | 41 | 1 | 25 † | 14,12 |
| D06 | Contract (Italian) — legacy `.doc` | UK | **8.8** | 49.6 min | 1% / 99% | 84 | 4 | 69 | 18 × ≤35 |
| D07 | Novation (English) | US | **8.6** | 35.0 min | 0% / 100% | 28 | 2 | 13 | 35,17 |
| **D03B** | **same document as D03 — batch pos 3, ARM** | UK | **8.6** | 32.0 min | 0% / 100% | 42 | 1 | 27 | 29,19,14 |
| D08 | Agreement (Finnish) | UK | **8.5** | 27.6 min | 0% / 100% | 43 | 2 | 28 | 21,16 |
| D02 | Agreement (Dutch) — richest | UK | **8.4** | 28.7 min | 1% / 99% | 59 | 5 | 43 † | 6 × ≤26 |
| D05 | Deed (Italian) | US | **8.4** | 38.8 min | 0% / 100% | 41 | 2 | 29 | 6×35,21 |

† ran on harness v1 — re-run, gate and iteration counts are not comparable. **Interruptions are excluded
from ACTIVE.** **Read D01 and D10 with the simplicity caveat in their grade reports:** between them they have
no tables, no footnotes, no comments, no definitions section and almost no auxiliary parts, so several
structure and formatting criteria score 10 on *absence* rather than capability. Their high scores are not
evidence the pipeline is stronger than the richer documents show.

**One cell was corrected on 2026-08-11: D03's re-runs read 40 and are 41.** Found on branch 4, when a new
instrument asserted this table against the private `analyse_log.py` that produced it and the assertion
failed. Confirmed by running that analyser on D03's own forensic log, which reports 41. **All 35 other
machine-produced cells — commands, gates and re-runs across twelve runs — reproduce exactly**, so the
corpus total is **400 re-runs, not 399**. `tools/gate_replay.py` now asserts the whole column on every run,
which is why a one-digit error in a public table is now a build failure rather than a reading exercise.

**Six conclusions from those runs, each replicated across documents:**

1. **Script time is 0–1%; model time 99–100%. Twelve runs from twelve.** **No efficiency work should touch
   the Python.**
2. **Runtime is `24.6 + 0.040 × paragraphs` minutes** — about **25 minutes of fixed overhead and 2.4 seconds
   a paragraph.** Translating is **43%** of the time; on a 24-paragraph document **96%** of the run is fixed
   cost. **The skill has one gear**, and that is the runtime problem.
3. **The 35-paragraph batch cap is correctly calibrated, and it is an ATTENTION cap, not a context cap.**
   Context was never the binding constraint on any run. **Evidence against raising it under Opus 5.**
4. **Context is not a constraint:** the skill-side peak is **6.4% of the 1M window** (8.3% on a profile
   heavier than anything observed). The live reasons to care about file size are **findability and
   truncation, not tokens.**
5. **The over-engineering is in capabilities, not in files.** No dead scripts, no orphan lexicons, only 4%
   duplicated prose — but **four shared capabilities across thirteen independent implementations**.
6. **Batch position degrades the POLICING, not the translation.** The controlled pair (same document, batch
   position the only variable) scored 9/9/9 on the translation criteria in both runs; every point the arm
   lost, it lost to out-of-pipeline defects the single run had found and repaired. **The consequence is an
   argument for the fixes, not for a batch rule.**

### 11.1 Step 20's graded run, 2026-12-14 — the three-document subset, criterion by criterion, in both variants

**Derived by script, never typed** *(`temp/s1215g_compare.py`, 2026-12-15)*: scores only, read from the grade reports
in the logs folder. The section above holds July's overall grades alone; **July's criterion scores come from the three
July grade reports, which hold all seventeen.** Controls: nine tables of 17 rows each, July's three overall grades equal
to the table above, December's six equal to the graders' hand-over notes. **D01, D08 and D04 in their original variant
are compared with July; the other variant, graded for the first time, is kept here as its first baseline.**

| # | criterion | D01 UK, July | Dec | ± | D01 US, Dec | D08 UK, July | Dec | ± | D08 US, Dec | D04 US, July | Dec | ± | D04 UK, Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Translation quality | 9 | 9 | 0 | 9 | 9 | 9 | 0 | 9 | 9 | 9 | 0 | 9 |
| 2 | Legal terminology | 9 | 9 | 0 | 9 | 9 | 9 | 0 | 9 | 9 | 9 | 0 | 9 |
| 3 | Document consistency | 9 | 9 | 0 | 10 | 9 | 10 | +1 | 10 | 7 | 9 | +2 | 10 |
| 4 | Readability | 7 | 9 | +2 | 9 | 8 | 9 | +1 | 9 | 9 | 9 | 0 | 9 |
| 5 | Translation completeness | 10 | 10 | 0 | 10 | 6 | 9 | +3 | 9 | 10 | 10 | 0 | 10 |
| 6 | Clause numbering | 10† | 10 | 0 | 10 | 10 | 10 | 0 | 10 | 10 | 10 | 0 | 10 |
| 7 | Document styles | 10 | 10 | 0 | 10 | 10 | 10 | 0 | 10 | 10 | 10 | 0 | 10 |
| 8 | Indentation and hierarchy | 9 | 10 | +1 | 10 | 9 | 10 | +1 | 10 | 9 | 10 | +1 | 10 |
| 9 | Tables preserved | 10† | 10 | 0 | 10 | 10† | 10 | 0 | 10 | 10† | 10 | 0 | 10 |
| 10 | Bold defined terms | 10 | 10 | 0 | 10 | 10 | 10 | 0 | 10 | 7 | 10 | +3 | 10 |
| 11 | Font fidelity | 10 | 10 | 0 | 10 | 10 | 10 | 0 | 10 | 10 | 10 | 0 | 10 |
| 12 | Page layout fidelity | 10 | 10 | 0 | 10 | 7 | 9 | +2 | 9 | 9 | 10 | +1 | 10 |
| 13 | Track changes fidelity | 10 | 10 | 0 | 10 | 7 | 6 | **−1** | 6 | 9 | 8 | **−1** | 9 |
| 14 | Incidental run properties | 10† | 10 | 0 | 10 | 10 | 8 | **−2** | 8 | 6 | 10 | +4 | 8 |
| 15 | English variant conformance | 10 | 10 | 0 | 10 | 10 | 10 | 0 | 10 | 10 | 9 | **−1** | 10 |
| 16 | Opens without error | 10 | 10 | 0 | 10 | 10 | 10 | 0 | 10 | 10 | 10 | 0 | 10 |
| 17 | **Overall** | 9.2 | 9.4 | +0.2 | 9.5 | 8.5 | 9.2 | +0.7 | 9.2 | 9.0 | 9.3 | +0.3 | 9.4 |

† July scored it 10 because the document has none of it, not on capability.

**Held the same, and not:** the grader is v3 in both. The harness is v2.2 in July and v2.4 in December, a declared
difference: re-run, gate and iteration counts are not comparable, the grades are the comparison. D01 was the first of a
batch of three in July and a run of its own in December, so its pair is not strictly like-for-like. Each side was graded
once, so a one-point difference has no measured error margin.

**Result: 48 pairs on criteria 1 to 16 — 12 higher, 32 equal, 4 lower; all three overall grades higher.** No drop is on
D01, and none is on criteria 1 to 5, the translation itself. The four:

| document | criterion | July → Dec | what explains it | its repair in step 3 of `PLAN-3-cowork-test.md`, read 2026-12-15 |
|---|---|---|---|---|
| D08 UK | 13, track changes | 7 → 6 | **B3**: the tidy-up removes three punctuation-only deletions. July's delivery also holds 9 of the source's 12 | ordered, for B3 |
| D08 UK | 14, run properties | 10 → 8 | **A14**, with **A10**: one highlighted date is delivered with its year unhighlighted. New in December: July's delivery has every year inside the highlight | **none ordered** |
| D04 US | 13, track changes | 9 → 8 | **F57**, the track-changes setting turned off, and **A26**, one doubled space. July's delivery has both | ordered, for F57 *(Wouter, 2026-12-15: keep the source's setting)* and for A26 |
| D04 US | 15, English variant | 10 → 9 | two British choices in a US text. **U1** holds one, a collective heading word. **No row holds the other**, a British word for the end of a period. July's delivery has both, once each, and scored 10 | **none ordered** |

**The first baselines show the same two weak places:** D08 US scores 6 and 8 on criteria 13 and 14, D04 UK scores 9 and 8.

**Step 20's own edits are not the cause, measured on its pull requests #230 to #234:** in the tidy-up script they
renamed variables and reworded one help text; in apply they reworded one message; repack they did not touch; the
heading's lexicon row is byte-identical to the August baseline; and of the 48 lines in the two trees that hold the other
word or its American form, one changed, in another term's spelling. **So no drop traces to the reconciliation — and acceptance *(iii)* of step 20, *no criterion
regressed against v3*, is still NOT MET as written:** four criteria are lower, one of them not fully explained by a
register row. What to do about that is Wouter's decision *(the question is filed, 2026-12-15)*.
