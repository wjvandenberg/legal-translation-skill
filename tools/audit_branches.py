# -*- coding: utf-8 -*-
"""THE STEP AUDIT — re-derive every claim steps 0, 1 and 2 make, by routes the tools
under audit do not use.

WHY THIS IS A COMMITTED TOOL RATHER THAN SCRATCH. Three throwaway audits were written before
this one. Each found real errors, and each was then DELETED — so the next session had to
rebuild the instrument before it could re-check anything, and the errors they found could not
be re-tested. An audit that cannot be re-run is a memory, not a control.

EVERY BUG THOSE THREE HAD IS FIXED HERE, and each fix is commented where it lives:

  1. It ran with the wrong branch checked out, so tools added by a later step appeared to
     produce no output at all. Everything now reads from git refs by name.
  2. A line-oriented exit scan missed `sys.exit(...)` split across two lines and MANUFACTURED
     a finding against a script that was fine.
  3. A bracket-counting entry count was +1 on every table, because the source has trailing
     commas. Counting separators is not counting entries.
  4. A signature comparison expected `root, variant` and the source says `root, variant='us'`,
     so a correct tool was reported as wrong.
  5. `(?i)changelog` matched a SCANNER named after changelogs.
  6. A string-prefix path test concluded `legal-translation-logs` sits inside
     `legal-translation`. Paths compare as PARTS, never as text.
  7. It ran skill scripts without the bytecode guard, leaving `__pycache__` inside the
     shipped trees -- a RECURRENCE, fixed once in the test runner and back through here.
  8. It SKIPPED a branch whose ref had been deleted, which is what happens to every branch
     the moment it is merged. So it stopped checking precisely when the work went live.
     A merged branch is not a missing one; it falls back to `main`.

AND IT CARRIES NO REAL STRINGS. The earlier versions hardcoded the very names they were
checking for, which made the auditor itself un-committable -- the exact defect this project
has now fixed in four separate scripts. Every needle is read from the private lists, so the
assertions are list-driven: "this shipped file contains NO name from the 93-pattern list" is
both stronger and publishable.

    uv run python tools/audit_branches.py
    uv run python tools/audit_branches.py --branch 0
"""
import ast
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tokenize
import zipfile
from pathlib import Path


def strip_comments(text):
    """Remove comment tokens, keeping code and string literals intact.

    A REGEX OVER SOURCE COUNTS A MECHANISM WHEREVER A MESSAGE MERELY DESCRIBES IT. Step 5
    added a comment to apply_translations_textmatch.py explaining the new exit-3 test, and
    that comment contains the literal `block_codes={2}` -- so the B1.chain1 scan below
    counted three call sites where the code has two. Filtering on shape cannot separate code
    from prose about code; tokenising can.

    DELIBERATELY DUPLICATED from tools/confirm_failure_chains.py, which needs the identical
    fix for the identical scan. These are standalone scripts with no shared module between
    them, and importing one from the other would execute its whole body. Named here so the
    duplication is a recorded decision rather than a discovery.

    BLANK THE COMMENT SPANS IN PLACE; do not rebuild the source from tokens. Joining token
    strings back together destroys the layout the regex depends on -- `block_codes={2}` comes
    back as five tokens on five lines and matches nothing, taking the count from 3 to ZERO.
    That is worse than the 3 it was fixing: a check reporting on an empty population.
    """
    lines = text.splitlines(keepends=True)
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, IndentationError):
        return text                      # never silently return LESS than we were given
    for tok in toks:
        if tok.type == tokenize.COMMENT:
            (r1, c1), (r2, c2) = tok.start, tok.end
            if r1 == r2:
                ln = lines[r1 - 1]
                lines[r1 - 1] = ln[:c1] + " " * (c2 - c1) + ln[c2:]
    return "".join(lines)

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
from sibling_dirs import logs_dir, private_dir, publication_versions  # noqa: E402  (register I-40)
PRIV = private_dir()
ARCH = publication_versions()
ONLY = None
if "--branch" in sys.argv:
    ONLY = sys.argv[sys.argv.index("--branch") + 1]

FAIL, OK, NOTE, SKIP = [], [], [], []


# ANY tool that invokes a skill script must carry this, not just the test runner. Importing
# a skill module drops a __pycache__ directory INSIDE uk/scripts or us/scripts; it is
# gitignored so it never shows in a diff, but tools/package.py zips the variant tree, so it
# would ship inside the .skill. The fix was first applied to tests/run_tests.py alone and the
# leak simply came back through the next tool that ran a skill script.
CLEAN_ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1",
                 PYTHONDONTWRITEBYTECODE="1")


def git(*a, binary=False):
    r = subprocess.run(["git", *a], capture_output=True, cwd=ROOT, env=CLEAN_ENV)
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def resolve(ref):
    """The branch ref if it still exists, otherwise `main` — because a MERGED branch is not
    a missing one. Once a branch is squash-merged and deleted, its content lives on main, and
    an audit that SKIPS at that point stops checking exactly when the work goes live. The
    first version skipped steps 1 and 2 the moment they were merged."""
    for cand in (ref, "main"):
        if subprocess.run(["git", "rev-parse", "--verify", "-q", cand],
                          capture_output=True, cwd=ROOT).returncode == 0:
            return cand
    return None


def claim(cid, text, got, want, conf="MEASURED"):
    good = got == want
    (OK if good else FAIL).append((cid, text, got, want))
    print(f"  {'OK  ' if good else 'FAIL'} {cid:<9} {text}")
    print(f"             re-derived {got!r} · claimed {want!r}   [{conf}]")
    sys.stdout.flush()


def head(t):
    print()
    print("=" * 98)
    print(t)
    print("=" * 98)
    sys.stdout.flush()


def load(name, env):
    p = Path(os.environ.get(env, PRIV / name))
    return ([l.strip() for l in p.read_text(encoding="utf-8").splitlines()
             if l.strip() and not l.lstrip().startswith("#")] if p.exists() else None)


NAMES = load("leakage-names.txt", "LEAKAGE_LIST_PATH")
DESC = load("corpus-descriptors.txt", "CORPUS_DESCRIPTORS_FILE")
if NAMES is None or DESC is None:
    print("CONTROL VOID — a pattern list is missing. The audit has NOT run.")
    sys.exit(2)
RX = [re.compile(p, re.I) for p in NAMES + DESC]

ZIPS = (("uk", "legal-translation (UK English).skill"),
        ("us", "legal-translation (US English).skill"))


# =========================================================================== STEP 0
def audit_b0():
    head("STEP 0 — the baseline")
    if not ARCH.exists():
        SKIP.append("step 0: publication archives unreachable")
        print("  SKIPPED — archives unreachable. This is a skip, not a pass.")
        return

    for variant, arc in ZIPS:
        z = zipfile.ZipFile(ARCH / arc)
        zf = [i for i in z.infolist() if not i.is_dir()]
        # The manifest (sub-step 21.3, 2026-12-11) is the tree's 199th file, added by design and absent from the
        # archive; step 0's claim is about the files the archive shipped.
        tracked = [l for l in git("ls-tree", "-r", "main", "--name-only", variant).splitlines()
                   if l and l != f"{variant}/manifest.json"]
        claim(f"B0.count.{variant}", f"{variant}/ is 198 files by archive and by git",
              (len(zf), len(tracked)), (198, 198))
        claim(f"B0.bytes.{variant}", f"{variant}/ byte total",
              sum(i.file_size for i in zf),
              3_651_835 if variant == "uk" else 3_667_750)

    # Bytes out of the object store, not a recomputed blob id — a different route from the
    # shipped test, so agreement is evidence rather than an echo.
    #
    # DELIBERATE CHANGES ARE SUBTRACTED, NOT EXCUSED. The trees stopped being byte-identical
    # the moment a fix step legitimately edited them. Deleting this comparison would have
    # thrown the guarantee away to avoid the paperwork; instead each divergence is named in
    # tests/baselines/baseline-divergences.json, and anything NOT named is still a failure.
    _div = ROOT / "tests" / "baselines" / "baseline-divergences.json"
    declared = (json.loads(_div.read_text(encoding="utf-8"))["divergences"]
                if _div.exists() else {})
    bad, n, dec = [], 0, 0
    for variant, arc in ZIPS:
        z = zipfile.ZipFile(ARCH / arc)
        for i in z.infolist():
            if i.is_dir():
                continue
            n += 1
            key = f"{variant}/{i.filename}"
            if git("show", f"main:{key}", binary=True) != z.read(i):
                if key in declared:
                    dec += 1
                else:
                    bad.append(key)
    print(f"  ---- {dec} declared divergence(s) from the archive, each named with the commit "
          f"that made it")
    claim("B0.bytes", "every file is byte-identical to its archive, or a DECLARED change",
          (n, len(bad)), (396, 0))

    touch = [l for l in git("log", "--all", "--format=%H", "--", "uk", "us").splitlines() if l]
    # Step 0 is the only commit that may touch the trees UNTIL a fix step does so
    # deliberately. Report the number rather than asserting one, so a later legitimate
    # change does not read as a regression.
    print(f"  ---- commits touching uk/ or us/ across all refs: {len(touch)}")
    initial = [l for l in git("ls-tree", "-r", touch[-1], "--name-only").splitlines() if l]
    claim("B0.initial", "the baseline commit holds 419 files", len(initial), 419)

    hist = [l for l in git("log", "--all", "--name-only", "--format=").splitlines() if l]
    # FIXED: `(?i)changelog` matched tools/changelog_confidentiality.py, a SCANNER named
    # after what it scans. The rule is about committed changelog CONTENT.
    bad_paths = sorted({l for l in hist if l.startswith("docs/")
                        or re.fullmatch(r"(?i)(.*/)?CHANGELOG(\.\w+)?", l)})
    claim("B0.nochangelog", "no docs/ path and no committed CHANGELOG in any commit",
          bad_paths, [])

    bl = json.loads((ROOT / "tests" / "baselines" / "graded-baselines.json")
                    .read_text(encoding="utf-8"))
    claim("B0.baselines", "twelve graded runs recorded", len(bl["runs"]), 12)
    # THE GRADE TABLE MOVED TO A3 SECTION 11 IN PHASE 3b STEP 5. This read CLAUDE.md alone and
    # so reported every one of the twelve as a mismatch the moment the table left -- one FAIL
    # standing for a relocation, which is a false alarm and no more useful than a false pass.
    # It searches A3 first now, then the charter for the transition. A table in NEITHER is still
    # a real failure: these grades are the never-regress baseline.
    #
    # FOUND BY audit_branches, NOT by the checks I re-ran after step 5. I re-ran
    # claudemd_claims and verify_md and neither touches this file -- which is the plan file's own
    # instruction to grep tools/ before moving a subsection, and I had written it without
    # following it.
    charter = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    a3_full = (ROOT / "evidence/EVIDENCE-a3-structure.md").read_text(encoding="utf-8")
    # SCOPED TO SECTION 11, and the scope is the whole fix. A3 ALREADY had a `| D03 | 98 | 33.1 |`
    # table of its own -- paragraphs and minutes, no grades -- hundreds of lines above the one
    # that arrived in step 5. An unscoped `re.search` finds that one first, reads no grade out of
    # it, and reports all twelve runs as mismatched. A needle that matches the wrong table by
    # position is the same defect class as a needle that matches the right thing by coincidence.
    _m11 = re.search(r"^## 11\..*", a3_full, re.S | re.M)
    a3 = _m11.group(0) if _m11 else ""
    mism, where = [], None
    for source, label in ((a3, "EVIDENCE-a3-structure.md section 11"),
                          (charter, "CLAUDE.md (pre-3b location)")):
        trial = []
        for r in bl["runs"]:
            m = re.search(r"^\|\s*\*?\*?" + re.escape(r["doc"]) + r"\*?\*?\s*\|(.+)$",
                          source, re.M)
            g = re.findall(r"\*\*(\d\.\d)\*\*", m.group(1)) if m else []
            if not g or float(g[0]) != r["grade"]:
                trial.append(f"{r['doc']}: json {r['grade']} vs table {g}")
        if not trial:
            mism, where = [], label
            break
        mism = trial
    print(f"    grade table read from: {where or 'NEITHER — that is the failure'}")
    claim("B0.grades", "every recorded grade matches the run table, wherever it lives",
          mism, [])


# =========================================================================== STEP 1
SENTINEL = 3


def script_verdicts(folder):
    """Can each script fail for a reason of its OWN? Balanced-paren scan, NOT line-oriented.
    FIXED: a line scan missed `sys.exit(...)` split across two lines and manufactured a
    finding against validate_translations.py, which demonstrably exits 1 and 2."""
    out = {}
    for p in sorted(folder.glob("*.py")):
        t = p.read_text(encoding="utf-8", errors="replace")
        own, sent = set(), False
        for m in re.finditer(r"sys\.exit\(", t):
            i, depth = m.end(), 1
            while i < len(t) and depth:
                depth += (t[i] == "(") - (t[i] == ")")
                i += 1
            arg = t[m.end():i - 1].strip()
            if re.fullmatch(r"\d+", arg):
                v = int(arg)
                if v == SENTINEL:
                    sent = True
                elif v != 0:
                    own.add(v)
            elif arg:
                own.add("computed")
        raises = len(re.findall(r"^\s*raise\s+\w", t, re.M))
        out[p.name] = {"blocks": bool(own) or raises > 0, "sentinel": sent}
    return out


def audit_b1():
    head("STEP 1 — the harness")
    ref = resolve("feature/test-harness")
    if ref is None:
        SKIP.append("step 1: neither its branch nor main could be resolved")
        print("  SKIPPED — no ref to read from.")
        return
    print(f"  reading from: {ref}")

    v = script_verdicts(ROOT / "uk" / "scripts")
    claim("B1.scripts", "20 pipeline scripts", len(v), 20)
    claim("B1.sentinel", "all 20 carry the exit-3 integrity sentinel",
          sum(x["sentinel"] for x in v.values()), 20)
    # BRANCH 5 MOVED BOTH OF THESE, and they are claims about the state branch 1 MEASURED
    # rather than about branch 1's work, so they follow the code. quality_check.py now
    # exits 2 on issues (register C3), which makes it the eighteenth script able to block
    # and removes it from the mute list. The figures are not edited toward an expectation:
    # tools/check_coverage.py derives the same two independently, and B1.agree below is what
    # asserts the two agree.
    # BRANCH 12 SLICE 12a MOVED THEM AGAIN, for the same reason: source_language_markers.py
    # gained Step 1c's `--declare` command, which exits 2 on a name or a workdir it refuses, so
    # it is the nineteenth script able to block and leaves the mute list. Measured, not
    # expected: this scan and check_coverage.py both re-derived 19 on 2026-10-09 (B1.agree).
    # BRANCH 12 SLICE 12b MOVED THEM A THIRD TIME: translate_numbering.py now exits 1 when a
    # declared, supported language leaves a word in numbering the document uses (Wouter,
    # 2026-10-12), so all 20 can block and the mute list is empty. Re-derived by both scans.
    claim("B1.verdict", "20 of 20 can block by exit or by raise",
          sum(x["blocks"] for x in v.values()), 20)
    claim("B1.mute", "none that cannot block",
          sorted(n for n, x in v.items() if not x["blocks"]),
          [])

    # RUN THE TOOL FROM THE REF, not from the checkout. This is the bug listed as (1) at the
    # top of this file, and the first attempt at fixing it only covered files READ from a
    # ref -- a tool INVOKED from the working tree is absent whenever a different branch is
    # checked out, and the audit reported "no parseable output" as a failure of the tool
    # rather than of itself.
    tool = ""
    cov = ROOT / "tools" / "check_coverage.py"
    if cov.exists():
        tool = subprocess.run([sys.executable, str(cov)], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", cwd=ROOT, env=CLEAN_ENV).stdout or ""
    else:
        blob = git("show", f"{ref}:tools/check_coverage.py", binary=True)
        if blob:
            tmp = ROOT / "temp" / "_audit_check_coverage.py"
            tmp.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_bytes(blob)
            tool = subprocess.run([sys.executable, str(tmp)], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", cwd=ROOT, env=CLEAN_ENV).stdout or ""
            tmp.unlink(missing_ok=True)
        else:
            SKIP.append("step 1: check_coverage.py not found on the checkout or the ref")
    m = re.search(r"(\d+) of (\d+) scripts carry a verdict", tool)
    # COMPARE THE TWO DERIVED FIGURES, not each against a literal. This claim is named "the
    # standing coverage tool agrees with this scan" and it compared check_coverage's number
    # against a hardcoded 17 — so it asserted a constant twice and never once asserted
    # agreement. Both tools would have had to be edited to the same new literal, and if they
    # ever drifted TOGETHER the claim would still have failed for the wrong reason. It now
    # compares the two scans, which is what its own text says it does.
    claim("B1.agree", "the standing coverage tool agrees with this scan",
          int(m.group(1)) if m else "no parseable output",
          sum(x["blocks"] for x in v.values()))
    m = re.search(r"NO CHECK THAT CAN BLOCK\D+(\d+) of (\d+)", tool)
    claim("B1.steps", "5 of 17 pipeline steps have no blocking check",
          (int(m.group(1)), int(m.group(2))) if m else None, (5, 17))

    # BOTH CHAINS WERE CLOSED BY STEP 5, so these two claims describe the repair rather
    # than the defect. tools/confirm_failure_chains.py is the standing guard on both and
    # measures chain 1 BEHAVIOURALLY; these stay as the cheap static half, because two
    # instruments asking the same question different ways is how this project catches a
    # check that passes for the wrong reason.
    ap_raw = (ROOT / "uk" / "scripts" / "apply_translations_textmatch.py").read_text(
        encoding="utf-8")
    ap = strip_comments(ap_raw)
    sites = [s for s in re.findall(r"block_codes=\{([^}]*)\}", ap) if re.search(r"\d", s)]
    # The two block_codes sets still omit 3, and that is no longer the defect: exit 3 is
    # tested explicitly BEFORE block_codes is consulted. So the claim asserts both halves —
    # the sets are unchanged, and the explicit test is present.
    claim("B1.chain1",
          "apply's 2 block_codes sites still omit 3, and exit 3 blocks before them",
          (len(sites), [s for s in sites if "3" in re.findall(r"\d+", s)],
           "if rc == _INTEGRITY_EXIT:" in ap),
          (2, [], True))

    ql = (ROOT / "uk" / "scripts" / "quality_check.py").read_text(encoding="utf-8").splitlines()
    g = next((i for i, l in enumerate(ql, 1) if re.match(r"^_?\w*integrity\w*\(\)", l)), None)
    mn = next((i for i, l in enumerate(ql, 1) if l.startswith("if __name__")), None)
    # ASSERT THE GUARD EXISTS AS WELL AS ITS POSITION. Testing only `g > mn` is satisfied by
    # a file with no guard call at all, because `g` is then None — a hole found in the
    # equivalent check in confirm_failure_chains.py by a negative test that DELETED the call
    # and watched the tool report the chain closed.
    claim("B1.chain2", "the quality gate's guard is present and sits ABOVE its __main__",
          (g is not None, mn is not None, g is not None and mn is not None and g < mn),
          (True, True, True))

    # READ FROM THE INDEX, NOT FROM `ref` -- AND THIS ONE CLAIM DIFFERS FROM EVERY OTHER IN
    # THIS BLOCK ON PURPOSE, 2026-09-02. Its neighbours ask what branch 1 DELIVERED, which is
    # a historical question `main` answers correctly. This one asks how many synthetic
    # fixtures the project HAS, which is a live inventory -- and reading `main` made it lag by
    # exactly one merge.
    #
    # THE FAILURE THAT SHAPE PRODUCES IS THE WORST KIND: GREEN ON THE BRANCH THAT BREAKS IT,
    # RED AFTERWARDS WHEN NOBODY IS LOOKING. `toc.notes.json` was added on 2026-09-02 while
    # this expected 13; on the branch `main` still held 13 files, so the claim passed and the
    # session recorded the suite green -- and the moment it merged, the count became 14 and
    # the claim went red with the branch already closed. Reading the INDEX means a fixture
    # added on a branch is counted on that branch, which is when the number can still be
    # fixed by whoever moved it.
    #
    # `git ls-files` reads the INDEX, so a new fixture counts once it is STAGED. That is
    # CLAUDE.md 5.3 point 5 working as intended rather than a limitation: stage first, then
    # scan, then record -- a scan whose denominator silently excludes an untracked file is
    # the same defect from the other end.
    fx = [l for l in git("ls-files", "tests/fixtures").splitlines() if l]
    # 11 UNTIL 2026-09-01, and the audit caught the correction rather than my remembering it.
    # Branch 6 built two fixtures it could not do without: cross-reference.docx, because no
    # existing fixture carried a field skeleton and STEP-B section 3.7's own list for branch 6
    # omits one, so finding A9 had no synthetic instrument at all; and toc.docx, because a
    # table of contents is CLIENT TEXT on the one document that has one, so the defect Wouter
    # reported on D06 page 2 could be measured but never SEEN from this side.
    #
    # 16 SINCE 2026-09-02, AND THE JUMP IS THREE FILES FOR TWO REASONS -- worth separating,
    # because one of them is a slip this claim caught after the fact rather than at the time.
    #
    #   +1 INHERITED AND ALREADY RED. `toc.notes.json` landed with the notes-sidecar change on
    #      2026-09-02 and this number was left at 13, so the claim went red on that commit and
    #      the session that made it recorded the suite as green. It counts FILES, not fixture
    #      DEFINITIONS, and a sidecar is a file -- which is the right behaviour and was simply
    #      not thought about. Fixed here rather than put on a list.
    #   +2 toc-widened.docx AND ITS SIDECAR, for the page-number widening. No corpus document
    #      carries a roman or prefixed page number -- only one of eleven has a table of
    #      contents at all -- so a synthetic page is the ONLY render that change can ever have.
    #
    # 20 SINCE 2026-09-02, the fourth slice: +4, two fixtures and their two sidecars, and BOTH
    # had to exist for a reason the corpus cannot supply.
    #
    #   whitespace-arms.docx    C17's damage is a MID-paragraph glue, and the three real
    #                           instances are every one of them a TRAILING space at a
    #                           paragraph end -- invisible on a page, and the document the
    #                           register row names carries none at all. So the corpus holds
    #                           the mechanism and not the damage.
    #   en-runs-offsets.docx    F16's shape CANNOT be in the corpus. The frozen intermediates
    #                           are the post-compliance artefact and the offsets are gated
    #                           BEFORE apply, so a run carrying a bad one never produced a
    #                           frozen intermediate. Measured 0 of 13, and the zero proved.
    #
    # 21 SINCE 2026-09-08, branch 7's first slice: +1, containers.notes.json. The fixture
    # itself already existed and was REBUILT rather than added -- from four shapes taken from
    # four register-row TITLES to twenty measured through the real apply. Its sdt shape was
    # the BLOCK form, which that row says in terms is untouched and correct; A16's defect is
    # the INLINE one, so the fixture built from the titles carried the one shape the row calls
    # fine. It gains a notes sidecar for the same reason the other four have one: a fixture's
    # notes are its INPUT and belong beside it, not invented by whichever tool drives it.
    #
    # 23 SINCE 2026-09-09, branch 7's second slice: +2, glossary.docx and its
    # glossary.notes.json. C19's part had no route in and no route out, and NEITHER is
    # reproducible from the corpus in the shape that matters -- 1 of 10 reachable documents
    # carries a glossary part at all, and the mechanism its register row describes
    # (`docPartObj`) is carried by NONE of them, the real one being `w:placeholder/w:docPart`.
    # So the fixture follows the measurement rather than the row, which is the same lesson
    # slice 1 filed one paragraph above, arriving a second time on the same branch.
    #
    # 24 SINCE 2026-09-09, branch 7's THIRD slice: +1, graphic-metadata.docx, and NO sidecar.
    # A19's surfaces are attributes and whole parts rather than paragraphs, so the fixture
    # needs no body notes at all; its header/footer scaffold is EXTRACTED and filled inside
    # tests/test_graphic_metadata.py, which is test_no_delivered_byte_moves.py's own
    # precedent and keeps the English visible in the test source.
    #
    #   graphic-metadata.docx   The corpus carries 14 graphics across 3 documents and NOT ONE
    #                           attribute of prose on any of them -- @descr 0, @title 0,
    #                           v:shape/@alt 0, and 0 in both shipped trees over 396 files
    #                           with a control firing. So there is no real-document instance
    #                           of translatable graphic metadata IN ANY FORM, and this
    #                           fixture is the only place A19 can be exercised. It is a NEW
    #                           fixture rather than an extension of headers-footers.docx
    #                           because test_no_delivered_byte_moves.py depends on that
    #                           fixture's BYTES, and its arm 2 -- the written auxiliary XML
    #                           being byte-identical old-vs-new -- is this slice's best free
    #                           regression signal precisely BECAUSE it carries no graphic.
    #
    # COUNTED BY LISTING, from `git ls-files`, never by adding a delta to the figure above.
    # This claim reads the INDEX, deliberately, and is the only one in this block that does --
    # so a fixture added on a branch must be STAGED before the number is right, and the claim
    # goes red while whoever moved it is still here rather than after the merge. IT HAS DONE
    # EXACTLY THAT ON EVERY SLICE THAT ADDED A FIXTURE, and states no count of how many,
    # because the count it stated went stale the next time it fired. Re-derived 29 against a
    # claimed 27 on branch 10 slice 3b, the run going red FIRST and the figure moved after:
    # lexicon-choice.docx and its shipped lexicon-choice.notes.json, TWO files from one
    # fixture, which is the reason this is counted by LISTING and never by adding a delta.
    # 31 SINCE 2026-09-24, branch 10 slice 4: +2, schedule-breaks.docx and its shipped
    # schedule-breaks.notes.json. B7's damage is a PAGE the source never had, and the only
    # corpus pages that show it are client text no one but Wouter may look at -- so a
    # synthetic page is the only render of it this side can ever make.
    # 33 SINCE 2026-09-25, branch 11 slice 2b: +2, zwsp-scaffolding.docx and its shipped
    # zwsp-scaffolding.notes.json. No fixture carried a U+200B (0 in every member and every
    # notes file), so the scrub had no synthetic page -- and the real ones are client text.
    # 35 SINCE 2026-09-28 (4), branch 11 slice 4a: +2, noop-wrappers.docx and its shipped
    # noop-wrappers.notes.json. B10's visible half -- a tab and a line break inside an empty tracked
    # insertion -- has no corpus page anyone but Wouter may look at, so this is its only render.
    claim("B1.fixtures", "committed synthetic fixtures", len(fx), 35)

    hits = 0
    for nm in fx:
        # `:path` IS THE INDEX BLOB, and it has to match where `fx` came from. Reading
        # `{ref}:{nm}` while the list comes from the index would throw on the first fixture
        # added by the branch under review -- and, worse, would scan the OLD content of any
        # fixture the branch had changed, reporting a confidentiality pass on bytes nobody is
        # about to commit.
        data = git("show", f":{nm}", binary=True)
        try:
            z = zipfile.ZipFile(io.BytesIO(data))
            text = b"".join(z.read(x) for x in z.namelist()).decode("utf-8", "replace")
        except zipfile.BadZipFile:
            text = data.decode("utf-8", "replace")
        hits += sum(1 for r in RX if r.search(text))
    claim("B1.clean", f"fixtures hit 0 of {len(RX)} confidentiality patterns", hits, 0)

    cat = logs_dir() / "frozen-intermediates.json"
    if cat.exists():
        c = json.loads(cat.read_text(encoding="utf-8"))["runs"]
        # (12, 37) UNTIL 2026-09-01, AND THE AUDIT IS WHAT CAUGHT THE CORRECTION. The
        # catalogue was keyed by DOC-ID, and D01 has two run directories -- the register
        # cites "an independently abandoned earlier run of the same document" as its proof
        # that A3's tab relocation is deterministic -- so the second silently overwrote the
        # first and one whole run's artefacts were never catalogued at all. Fixed in
        # tools/freeze_intermediates.py (keyed by directory) during branch 6, which needed
        # this catalogue as its byte-comparison baseline. The count rose 12 -> 13 and 37 ->
        # 39; nothing was added to the logs folder, and nothing moved.
        claim("B1.frozen", "documents catalogued / artefacts",
              (len(c), sum(len(x["files"]) for x in c.values())), (13, 39))
        # FIXED: a string-prefix test said legal-translation-logs sits inside
        # legal-translation. Paths compare as PARTS.
        claim("B1.outside", "the catalogue lives OUTSIDE the repository",
              ROOT.resolve() in cat.resolve().parents, False)
    else:
        SKIP.append("step 1: frozen-intermediate catalogue unreachable")


# =========================================================================== STEP 2
STEP2_MERGE = "75d0029"   # Branch 2 — the parity check (#5), 2026-08-07: the drift its B2 rows record


def table_entries(source, name):
    """Entry count by COUNTING ELEMENTS, not separators. FIXED: counting top-level commas
    was +1 on every table because the source uses trailing commas. `source` is the text."""
    tree = ast.parse(source)
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(
                isinstance(x, ast.Name) and x.id == name for x in n.targets):
            v = n.value
            if isinstance(v, (ast.List, ast.Tuple, ast.Set)):
                return len(v.elts)
            if isinstance(v, ast.Dict):
                return len(v.keys)
    return None


def audit_b2():
    head("STEP 2 — the parity check")
    ref = resolve("feature/variant-parity-check")
    if ref is None:
        SKIP.append("step 2: neither its branch nor main could be resolved")
        print("  SKIPPED — no ref to read from.")
        return
    print(f"  reading from: {ref}")

    # PINNED to the revision the claims describe. These three rows record the drift the parity
    # check was BUILT to hold; step 20.4 (2026-12-11) made the two trees' scripts one program
    # text, so read from today's tree they turned false for the right reason. Read from step 2's
    # own merge commit they stay what they always claimed: the drift as it stood then.
    def at_step2(tree):
        return git("show", f"{STEP2_MERGE}:{tree}/scripts/post_process.py")

    pinned = bool(at_step2("uk") and at_step2("us"))
    if not pinned:
        SKIP.append(f"step 2: revision {STEP2_MERGE} not in this clone (shallow?) - the pinned rows cannot be read")
        print(f"  SKIPPED the three pinned rows - {STEP2_MERGE} is not in this clone.")
    for name, want in (("UK_SPELLING", (37, 60)), ("US_SPELLING", (34, 91))) if pinned else ():
        claim(f"B2.{name}", f"{name} entry counts at step 2's merge {STEP2_MERGE}",
              (table_entries(at_step2("uk"), name), table_entries(at_step2("us"), name)), want)

    # FIXED: the earlier version expected `root, variant` and the source says
    # `root, variant='us'`, so a correct tool was reported as wrong. Compare the PARAMETER
    # COUNT, which is the claim being made.
    def params(source):
        for n in ast.walk(ast.parse(source)):
            if isinstance(n, ast.FunctionDef) and n.name == "fix_article_to_clause":
                return len(n.args.args)
        return None
    if pinned:
        claim("B2.sig", f"the tidy-up function took one MORE parameter in one tree at {STEP2_MERGE}",
              (params(at_step2("uk")), params(at_step2("us"))), (1, 2))

    bl = ROOT / "tests" / "baselines" / "known-divergences.json"
    if not bl.exists():
        SKIP.append("step 2: divergence baseline not present on this checkout")
        return
    base = json.loads(bl.read_text(encoding="utf-8"))["divergences"]
    claim("B2.unique", "no duplicate identity in the baseline",
          len({d["key"] + "|" + d["kind"] + "|" + d["detail"] for d in base}), len(base))

    # THE ACCEPTANCE TEST: the row that reached a client. Identified by its FILE and its
    # shape, never by quoting a real string.
    #
    # The row is IDENTICAL in both trees, and that is the whole point of the finding — so
    # the two trees must be judged differently, not alike. In the UK tree it renders the
    # other variant's form and is a defect; in the US tree it renders the right form merely
    # without its counterpart. Expecting the wrong-variant flag in BOTH trees was this
    # audit's error, not the tool's: the tool discriminating between them is it working.
    rows = [d for d in base
            if d["kind"] == "single-variant-row"
            and "polish-general-legal" in d["key"]
            and "paragraf" in d["key"]]
    seen = sorted({d["key"].split("/")[0] for d in rows})
    wrong = sorted({d["key"].split("/")[0] for d in rows if "OTHER variant" in d["detail"]})
    claim("B2.U1", "the row that reached a client is caught in both trees, and flagged as "
                   "the WRONG variant in the UK tree only",
          (seen, wrong), (["uk", "us"], ["uk"]))

    arms = sorted({d["key"].split("/")[0] for d in base if d["arm"] == "within-tree"})
    claim("B2.arms", "the within-tree arm produced findings in BOTH trees", arms, ["uk", "us"])

    r = subprocess.run([sys.executable, str(ROOT / "tools" / "parity_check.py")],
                       capture_output=True, text=True, encoding="utf-8", cwd=ROOT, env=CLEAN_ENV)
    claim("B2.exit", "the check exits 0 against its own baseline", r.returncode, 0)


# ===========================================================================
if ONLY in (None, "0"):
    audit_b0()
if ONLY in (None, "1"):
    audit_b1()
if ONLY in (None, "2"):
    audit_b2()

head("VERDICT")
print(f"  {len(OK)} confirmed · {len(FAIL)} FAILED · {len(SKIP)} skipped · {len(NOTE)} note(s)")
for cid, text, got, want in FAIL:
    print(f"      FAIL {cid}: {text}")
    print(f"           re-derived {got!r} · claimed {want!r}")
for s in SKIP:
    print(f"      SKIPPED (not a pass): {s}")
print()
print("  An audit reporting NOTHING found is evidence it was too shallow, not that the")
print("  work was clean.")
print("=" * 98)
sys.stdout.flush()
sys.exit(1 if FAIL else 0)
