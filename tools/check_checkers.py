#!/usr/bin/env python3
"""check_checkers.py - is this project's copy of each standard script current?
CHECKER VERSION 25 (2026-12-02)

v25 - A MISSING FAST LIST IS NAMED AS THE OPENING'S DECISION (phase 10, sub-step 7). Once the shared run_tests.py
can run --fast, a project holding tools/run_tests.py gets one more row, `tests.fast`: CURRENT when a verify.config.json
at its root or one folder down has a `fast` key under `tests`; ABSENT when `checkers.declared_absent` names
`tests.fast` with its reason; MISSING - a decision, counted like any other - when it has neither, because until it
declares one every push owes a full run (Wouter's answer 4: the list is declared at the project's next opening). No
row where the shared runner has no --fast or the project has no runner, so nothing changes for a project the fast
check cannot reach.

Every project gets its OWN COPY of the standard scripts in its tools\\ folder. Copies drift:
the shared one gets fixed and yours does not hear about it, or yours gets edited and the fix
never travels back. Three very different situations look identical from the outside:

    * someone changed this copy on purpose, for a good project-specific reason
    * the shared copy moved on and this one is simply out of date
    * someone edited it carelessly and told nobody

This script tells them apart. Run it from a project root:

    uv run python tools/check_checkers.py
    uv run python tools/check_checkers.py --adopt        # IT WRITES - see ADOPT below
    uv run python tools/check_checkers.py --selftest

VERDICTS, one per file:
    CURRENT   byte-identical to the shared copy - nothing to do
    STALE     the shared copy has a higher CHECKER VERSION - re-copy it
    FORKED    locally changed AND the reason is recorded in a header - fine, a decision
    DIVERGED  locally changed with NO recorded reason - a finding, not a decision
    ABSENT    the shared folder has it, this project does not, AND THAT WAS DECLARED - a
              decision somebody took, recorded where the next reader can see it
    MISSING   the shared folder has it, this project does not, and nothing says why - a
              finding, not a decision, and the same distinction FORKED draws against DIVERGED
    UNKNOWN   present in both but neither declares a CHECKER VERSION
    N/A       the hook row only - nothing of the house's to compare; not a finding

AND ONE ROW FOR THE HOOK, hooks/pre-push, SINCE v21. Until then no report covered a hook at all: a
whole copy and a project's own hook carrying the house's full-run block both drifted in silence -
measured on 2026-10-22, six folders held one, and one was an older copy, with no full-run block,
that nobody had listed. The hook carries no CHECKER VERSION, so OLD is told from EDITED by the house's own history,
as --adopt does: a file, or a block between its `# >>>` and `# <<<` markers, that the house once
shipped is STALE; one it never shipped is DIVERGED, or FORKED under a header. A project with no
hook, or with one of its own and no block, is N/A - whether every project carries the push check
is the rollout's decision, not drift. --adopt never writes the hook: a whole copy over a combined
one would delete the project's own guard.

ABSENT AND MISSING WERE ONE VERDICT UNTIL v12, AND THAT MADE THE DOCSTRING BELOW FALSE.
classify() returned the same ABSENT either way, so --absent changed the wording of a row and
nothing else: a project holding NONE of the tracked scripts reported "0 needing a decision"
and exited 0, while printing a row per script each saying "declare it or copy it". THE SUMMARY
CONTRADICTED ITS OWN ROWS - and a never-propagated project was indistinguishable from one
perfectly in step, which is the reading that matters when the whole point of a run is to find
out whether anything has arrived yet.

A FORK IS DECLARED BY A HEADER LINE, the same discipline as a house contract template
amended for one counterparty - you note on the amended copy that it is amended and why:

    # FORKED FROM standard-scripts v2 ON 2026-08-20 BECAUSE this project's fixtures are
    # intentionally not UTF-8, so the encoding check has to be relaxed here.

Exit 0 if every file is CURRENT, FORKED or a declared ABSENT. Exit 1 on STALE, DIVERGED,
MISSING or UNKNOWN - those need a decision from a person. Exit 2 when the comparison
COULD NOT RUN at all, because no tracked script was found to compare against - which is
not the same fact as having compared them and found nothing wrong.

TWO WAYS TO DECLARE AN ABSENCE, AND ONLY ONE OF THEM CAN CARRY THE REASON.

    --absent name.py,other.py          ad-hoc, for one run
    verify.config.json                 durable, and it REQUIRES a reason per entry

        "checkers": {
          "declared_absent": {
            "auto_mode.py":       "this project runs no unattended chain",
            "auto_mode_guard.py": "declared with the counter - it cannot start without it"
          }
        }

The two are a UNION: the config is the standing decision, --absent adds to it for a single
run, and neither overrides the other.

A BLANK REASON IS REFUSED, AND THE FILE STAYS MISSING. That is the whole point of putting
declarations in a file: a command line cannot hold a reason, so until v13 the reason for
every absence lived in a document no script read, and the distinction between ABSENT and
MISSING rested on something unenforceable. An entry with an empty reason is not a quieter
declaration - it is a decision nobody made, and it reads afterwards exactly like one
somebody did. (Same rule, and the same wording, as run_tests.py's entry_points_exempt.)

A STALE DECLARATION IS A FINDING TOO, IN THE OTHER DIRECTION. If a script is declared
absent and the project HAS it, the declaration has outlived its reason - and a stale
exemption is not inert: it silently absorbs the next real change to that file, because
nobody rereads a line that never fires. Both directions, or the mechanism only works while
somebody remembers to maintain it.

THE ROSTER ARM, --roster, AND WHY IT IS HERE RATHER THAN IN A CROSS-DOCUMENT CHECKER.
Somewhere a document lists the scripts and the version of each - a charter's checker
roster, a changelog's. That list is a SECOND place recording what the docstrings already
say, and it is kept in step by memory alone:

    uv run python tools/check_checkers.py --roster ../TEMPLATE-CHANGELOG.md

Measured in the house that wrote this: such a roster had gone stale SEVEN times, and five
of the seven were found only when somebody retyped the whole list from scratch. One
staleness ran for days with the list naming THREE scripts against a folder holding sixteen.

IT IS NOT A CROSS-DOCUMENT CHECK, WHICH IS THE WHOLE REASON IT LIVES HERE. A cross-document
checker compares a document to another DOCUMENT; this compares a document to the FOLDER -
the derived kind, which that checker excludes by design. This script already reads every
docstring's CHECKER VERSION and already locates the folder, so the arm is an addition
rather than a new instrument.

    ROSTER OK       named, and the version matches the docstring
    ROSTER WRONG    named at a version the docstring does not carry - the drift
    ROSTER UNLISTED a script the folder holds and the roster never mentions
    ROSTER GHOST    a script the roster names and the folder does not have

THE REGION IS DELIMITED, AND AN ABSENT DELIMITER IS VOID RATHER THAN CLEAN. The roster
document also DISCUSSES past versions in prose - "verify_md.py stood at v18 against v19" -
and a scan of the whole file would read those as roster rows and report drift that is only
history. So the list sits between two marker lines, and a file without them cannot be
judged at all:

    <!-- ROSTER:BEGIN -->  ... the list ...  <!-- ROSTER:END -->

Without --roster the arm prints N/A and says so. It never silently does not run: a check
that opened no file is VOID, never CLEAN.

ADOPT, --adopt: A STALE COPY IS COPIED AND PROVED, NEVER RE-TESTED. A shared script's tests
run once, in the session that fixed it; a project copies the new version byte for byte and
runs nothing else for it. Two projects once each re-tested the same new version as if it
were their own change, which is the cost this option exists to remove. For every STALE row:

    ADOPTED       copied, re-read from disk, its sha-256 equal to the shared one, and the
                  house commit named - the last to change the file
    REFUSED       FORKED, DIVERGED or UNKNOWN - never overwritten. Or STALE but not provably
                  safe: the shared file is not its committed version (its tests may never
                  have run), or the copy matches no version the shared folder ever shipped
    PROOF FAILED  the bytes on disk are not the shared bytes - the old copy is put back, exit 2

IT WRITES, and nothing else is run but git, to name commits. It then prints the ordinary
report, whose exit code it keeps. A MISSING file is not copied: copy-or-declare is a decision.

AND AN ADOPTION IS FOUR EDITS, NOT ONE (v24) - the copy, its selftest in the project's runner,
every list there naming the house copies, and its config entry point. Both texts a person adopts
by - this option's closing lines and MISSING's guidance - name all four, numbered: an adoption of
2026-11-05 did the first, and a full run found the last two after the commit, which cost a whole
second full run. Only the copy is this option's to make; the other three are the project's.

WHY A LOWER VERSION IS NOT ENOUGH TO OVERWRITE. classify() calls any copy with a lower
CHECKER VERSION STALE, whatever else in it differs - so an old copy carrying an undeclared
local fix reads STALE, and copying over it would destroy the fix. The copy is adopted only
when its blob is one the shared file has held, renames followed: then it is merely OLD.

THE FIRST ADOPTION RUNS THE SHARED COPY. A project's own copy older than this version has no
--adopt, so run the shared one from the project root - it finds its folder by walking up, as
the drift check does: uv run python <the shared folder>/check_checkers.py --adopt

KEPT WHOLE, REVIEWED 2026-11-01. --adopt is the one part that writes, and it reuses the
report's own classification, so splitting it out would copy or import the classifier for no
gain. Ask again at a second command that writes files, or at 1,300 live lines.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

# THE ONE THING DELIBERATELY DUPLICATED FROM house_common.py, AND THE REASON IT HAS TO BE.
# A report that crashes on a character the terminal's codepage cannot encode reports nothing
# - and this script must keep running when house_common.py is ABSENT, because reporting that
# absence is its job. Importing the shared guard would mean an ImportError instead of the
# finding. Four lines, declared here rather than shared: see CHANGELOG.md.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Scripts a project is expected to hold a copy of, and to keep in step. README is
# documentation, not a checker. new_charter.py is deliberately absent too: it is a
# GENERATOR run once at kickoff, not a control a project keeps running, so a project has
# no reason to hold a copy and drift in it cannot weaken any check. It carries a CHECKER
# VERSION anyway, so the roster in TEMPLATE-CHANGELOG.md can quote one that is real.
# review_scripts.py is absent for the same reason and one more: it reviews the SHARED
# folder only, so a copy of it inside a project would have nothing to review.
#
# house_common.py IS tracked, and it is the one entry that is not a checker. Every checker
# imports it, so a project holding verify_md.py without it has a checker that cannot start
# at all. That has to surface here as ABSENT - a decision a person makes - rather than as an
# ImportError at the moment someone finally runs the checks.
# AUTO MODE'S TWO FILES ARE TRACKED FOR THE REASON house_common.py IS: a project holding the
# guard without the counter has a guard that CANNOT START, because the guard imports the
# counter's state reader - and a control that cannot start is the one failure that must never
# be a surprise at the worst moment. A project that never runs an unattended chain DECLARES
# the two - '--absent auto_mode.py,auto_mode_guard.py' - and passes.
# THAT SENTENCE USED TO READ "ABSENT is not a failing verdict, so a project ... simply reports
# two absent files and passes", AND THE REASONING WAS SOUND FOR TWO FILES OF TWELVE. It was
# never asked at TWELVE of twelve - the population propagating this house's regime creates on
# its first day in a new project - where the same silence reports a project that has received
# nothing as one needing no decision. The cost of the change is a one-off declaration; the
# cost of leaving it was an instrument that could not tell arrival from completion.
#
# verify_crossdoc.py IS TRACKED, AND THE TEST WAS ALREADY WRITTEN DOWN. trace_instructions.py
# is deliberately NOT in this list because it is an INSTRUMENT A PERSON READS, and the
# recorded reason says the accepted cost of an unreported drift is "tolerable for an
# instrument a person reads, NOT FOR A CHECKER THAT GATES". verify_crossdoc gates - it exits
# 1 on a disagreement - so the same sentence puts it in.
#
# verify_refs.py AND cycle_evidence.py JOIN ON THAT SAME SENTENCE, 2026-08-31 - and the
# second of the two is a CLASS fix, not a by-product. cycle_evidence.py was adopted on
# 2026-08-27 and its changelog entry says nothing at all about tracking; it gates, since its
# `check` exits 1 and refuses a commit, so the recorded test puts it in and silence is what
# left it out. Adding only the script this session happened to write would have been fixing
# the caller that bit and leaving caller N+1 carrying the same gap - which is how the next
# one surfaces later as an unconnected bug. A project holding neither DECLARES both and
# passes - see the note above on why a declaration is now required rather than optional.
# verify_confidential.py JOINS ON THAT SAME SENTENCE, 2026-09-02. It GATES - exit 1 on a
# forbidden phrase in a tracked file or in a repository's history - so the recorded test puts
# it in, and the accepted cost of an unreported drift ("tolerable for an instrument a person
# reads, NOT FOR A CHECKER THAT GATES") does not apply. It is also the entry whose drift
# matters most: a confidentiality scanner that has silently fallen behind reports CLEAN.
# purpose_guard.py JOINS ON THAT SAME SENTENCE, 2026-09-23 - twelve days late, and found by a
# project installing it rather than by this list. It GATES harder than any checker here: as a
# PreToolUse hook it REFUSES an edit outright, exit 2. Its v2 fixed a real hole (gap 87 - every
# session after a day's first inherited the first one's line), and a project on v1 kept that hole
# while this report printed nothing about it: a stale guard is the one drift that reads as a
# working control. Its selftest and --probe run under run_tests, so the recorded test puts it in.
# install_hooks.py JOINS ON THAT SAME SENTENCE, 2026-09-28 (v18). Its --check exits 1 when a guard is
# missing or no longer bites, so it gates; a project holds its copy in tools/; and its own header says
# a lower CHECKER VERSION there means STALE - a claim this list never checked. Found when a project's
# copy could not pass its own selftest (install_hooks v5) and nothing here would have said so.
# auto_mode_headless.py (v5) is in the same state - versioned, untracked, unexplained - and is LEFT
# for Wouter's decision, since each entry gives every project one more line to decide.
# verify_charter.py JOINS 2026-10-12 (v19), and it needs no argument: it is verify_md.py's six
# charter checks, split out, and verify_md.py v30 FAILS six rows without it. A project holding
# v30 and not this file would be told so only by those FAILs - this list tells it first.
# board_guard.py JOINS ON ITS FIRST DAY, 2026-11-05 (v23), and on purpose_guard's own sentence: as a
# PreToolUse hook it REFUSES a call outright, exit 2, so it gates harder than any checker - and
# install_hooks.py v12 installs it by default, so a project holding v12 and no copy of this file
# would be told so only by an install that reports the guard ABSENT. Joining late cost the last
# guard twelve days of a stale copy nothing reported; joining on day one costs nothing.
TRACKED = ["house_common.py", "verify_md.py", "verify_charter.py", "verify_code.py",
           "verify_deliverable.py", "verify_crossdoc.py", "verify_refs.py",
           "verify_expected.py", "verify_confidential.py", "cycle_evidence.py",
           "check_checkers.py", "run_tests.py", "auto_mode.py", "auto_mode_guard.py",
           "purpose_guard.py", "install_hooks.py", "board_guard.py"]


def default_shared() -> Path:
    """Find the shared folder WITHOUT hardcoding a machine path.

    This file is COPIED into project repos, and some of those repos are public - so an
    absolute path here publishes a username and a directory layout, and breaks on any other
    machine. Same rule as every pattern list in this house: the tool ships, the location does
    not.

    Order: an explicit HOUSE_SCRIPTS_DIR, then a folder named 'standard-scripts' found by
    walking up from wherever this file sits - checked BOTH as a direct child of each parent
    and one level down under 'templates', because the shared folder lives inside the
    template repository so that both can be committed and pushed as one thing.

    That second candidate is not defensive coding, it is the fix for a real break: with the
    scripts at <root>/templates/standard-scripts/, a project at <root>/myproject/tools/
    walks up through myproject and <root> and finds no 'standard-scripts' child at either.
    The lookup silently fell back to the file's own directory and every comparison became
    a file against itself.

    AND A CANDIDATE MUST CONTAIN A CHECKER, NOT MERELY CARRY THE RIGHT NAME. Matching on
    the name alone is how an emptied folder left behind by a move SHADOWS the real one:
    measured here, an old <root>/standard-scripts/ that had been moved out from under
    won the name match, held no checkers, and the run reported VOID. Exit 2 was the right
    answer to the wrong folder, which is the worst kind of correct.
    """
    env = os.environ.get("HOUSE_SCRIPTS_DIR")
    if env:
        return Path(env)
    here = Path(__file__).resolve()
    for parent in here.parents:
        for candidate in (parent / "standard-scripts",
                          parent / "templates" / "standard-scripts"):
            if candidate.is_dir() and any((candidate / n).is_file() for n in TRACKED):
                return candidate
    return here.parent


SHARED_DEFAULT = default_shared()
VERSION_RE = re.compile(r"CHECKER VERSION\s+(\d+)")
FORK_RE = re.compile(r"^#\s*FORKED FROM\s+\S+\s+v(\d+)\s+ON\s+(\S+)\s+BECAUSE\s+(.+)$",
                     re.I | re.M)

CURRENT, STALE, FORKED, DIVERGED, ABSENT, MISSING, UNKNOWN, NA = (
    "CURRENT", "STALE", "FORKED", "DIVERGED", "ABSENT", "MISSING", "UNKNOWN", "N/A")
# MISSING JOINED THIS SET IN v12, AND THE PAIR IT COMPLETES IS THE ARGUMENT FOR IT. An absence
# and a declared absence are as different as DIVERGED and FORKED, and that pair has always been
# split here: one is a finding, the other is a decision with its reason on the record. Absence
# was the one place this script asked for a declaration and then ignored whether it got one.
FAILING = {STALE, DIVERGED, MISSING, UNKNOWN}


CONFIG_NAME = "verify.config.json"
CLI_REASON = "declared on the command line for this run (no reason recorded)"


def read_declared_absent(project: Path):
    """Return ({name: reason}, [(name, why refused)]) from the project's config.

    THE SECOND RETURN VALUE IS THE POINT. An entry whose reason is blank is NOT quietly
    dropped, because a dropped entry is indistinguishable from one nobody wrote: it comes
    back as a refusal the report prints, and the file stays MISSING.

    READ WITH 'utf-8-sig', WHICH STRIPS A BYTE-ORDER MARK AND IS IDENTICAL TO 'utf-8' WHEN
    THERE IS NONE. Windows PowerShell writes that mark by default, so a config created the
    most obvious way on this platform is not malformed to a person and is malformed to
    json.loads.

    AND THE PARSING IS DUPLICATED FROM house_common.py DELIBERATELY, for the same reason
    the stdout guard above is: this script must keep running when house_common.py is the
    very file that is ABSENT, and importing it would turn that finding into an ImportError.
    A malformed or unreadable config degrades to NO DECLARATIONS rather than raising - the
    conservative direction, since the effect is that absences FAIL rather than pass.
    """
    f = project / CONFIG_NAME
    if not f.is_file():
        return {}, []
    try:
        raw = json.loads(f.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, OSError):
        return {}, [("(the config itself)", f"{f.name} could not be parsed - no declaration "
                                            f"in it counts, so absences FAIL rather than pass")]
    section = raw.get("checkers") or {}
    entries = section.get("declared_absent") or {}
    if not isinstance(entries, dict):
        return {}, [("(the config itself)", "'checkers.declared_absent' is not an object of "
                                            "{name: reason} - no declaration in it counts")]
    declared, refused = {}, []
    for name, reason in entries.items():
        text = reason.strip() if isinstance(reason, str) else ""
        if not text:
            refused.append((name, "declared absent with NO REASON - refused, so it is still "
                                  "MISSING. A blank reason prints as a decision nobody made"))
            continue
        declared[name] = text
    return declared, refused


def stale_declarations(project: Path, shared: Path, declared):
    """Names declared absent that the project actually HAS - the other direction.

    A declaration that has outlived its reason is not inert. Nobody rereads a line that
    never fires, so it sits there absorbing the next real change to that file.
    """
    out = []
    for name in sorted(declared):
        if (shared / name).is_file() and (project / "tools" / name).exists():
            out.append(name)
    return out


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def version_of(text: str):
    m = VERSION_RE.search(text)
    return int(m.group(1)) if m else None


def classify(local: Path, shared: Path, declared_absent):
    """Return (verdict, detail)."""
    if not shared.exists():
        return None, None                      # not a tracked script here
    if not local.exists():
        if local.name in declared_absent:
            # A dict since v13, so the REASON travels with the verdict and a reader of the
            # report never has to go and find out whether one was ever recorded.
            reason = declared_absent[local.name] if isinstance(declared_absent, dict) else ""
            return ABSENT, f"declared: {reason}" if reason else "declared not needed"
        return MISSING, "shared folder has it, this project does not - declare it or copy it"
    if sha(local) == sha(shared):
        return CURRENT, ""
    lt, st = local.read_text(encoding="utf-8", errors="replace"), \
        shared.read_text(encoding="utf-8", errors="replace")
    lv, sv = version_of(lt), version_of(st)
    fork = FORK_RE.search(lt)
    if fork:
        return FORKED, f"from v{fork.group(1)} on {fork.group(2)}: {fork.group(3)[:60]}"
    if lv is None or sv is None:
        return UNKNOWN, "differs, and no CHECKER VERSION on one side - cannot judge"
    if sv > lv:
        return STALE, f"local v{lv}, shared v{sv} - re-copy from the shared folder"
    if lv > sv:
        return DIVERGED, (f"local v{lv} is AHEAD of shared v{sv} - a fix was made here and "
                          "never promoted. Promote it or declare the fork")
    return DIVERGED, (f"same version (v{lv}) but different content - an undeclared local "
                      "edit. Record why, or re-copy")


def run(project: Path, shared: Path, declared_absent):
    rows = []
    for name in TRACKED:
        v, d = classify(project / "tools" / name, shared / name, declared_absent)
        if v is not None:
            rows.append((name, v, d))
    return rows


# ------------------------------------------------------------------------------ the hook

HOOK = "hooks/pre-push"
BLOCK_BEGIN = b"# >>> THE FULL RUN AT THE PUSH"
BLOCK_END = b"# <<< THE FULL RUN AT THE PUSH"


def _marker(data: bytes, mark: bytes) -> int:
    """Where a marker LINE starts, or -1. A marker quoted inside another line is prose about the
    block, not the block - matched anywhere, one in a comment above it read as inverted markers."""
    m = re.search(rb"(?m)^" + re.escape(mark), data)
    return m.start() if m else -1


def hook_block(data: bytes):
    """The full-run block, both marker lines included. None when there is none; b"" when only
    one marker is there, or they are inverted - a block that cannot be read is not an absent one."""
    a, b = _marker(data, BLOCK_BEGIN), _marker(data, BLOCK_END)
    if a == -1 and b == -1:
        return None
    if a == -1 or b == -1 or b < a:
        return b""
    e = data.find(b"\n", b)
    return data[a:len(data) if e == -1 else e + 1]


def _blob(shared: Path, blob: str) -> bytes:
    """A blob's exact bytes - _git's decoded and stripped text would spoil a byte comparison."""
    try:
        r = subprocess.run(["git", "cat-file", "blob", blob], cwd=shared, capture_output=True)
    except OSError:
        return b""
    return r.stdout if r.returncode == 0 else b""


def classify_hook(project: Path, shared: Path):
    """(verdict, detail) for the project's tools/hooks/pre-push; (None, None) when the house has none.

    THE ORDER IS THE POINT. A whole file the house shipped is checked before the block, so an old
    whole copy whose block happens to match today's still reads STALE; a FORKED header wins before
    any history, as in classify(); and without readable history only a byte-equal block can pass.
    """
    source = shared / HOOK
    if not source.is_file():
        return None, None
    local = project / "tools" / HOOK
    if not local.is_file():
        return NA, "no tools/hooks/pre-push here - nothing to compare"
    mine, house = local.read_bytes(), source.read_bytes()
    if mine == house:
        return CURRENT, ""
    block, house_block = hook_block(mine), hook_block(house)
    if block == b"":
        return UNKNOWN, "a full-run marker without its partner - the block cannot be read"
    fork = FORK_RE.search(mine.decode("utf-8", "replace"))
    if fork:
        return FORKED, f"from v{fork.group(1)} on {fork.group(2)}: {fork.group(3)[:60]}"
    _, shipped, why = house_record(shared, HOOK)
    if why is None:
        rc, blob = _git(shared, "hash-object", f"--path={HOOK}", "--stdin", data=mine)
        if rc == 0 and blob in shipped:
            return STALE, f"the house's hook as shipped in {shipped[blob]} - re-copy hooks/pre-push whole"
    if block is not None and block == house_block:
        return CURRENT, "the full-run block is the house's; the lines around it are this project's own"
    if why:
        return UNKNOWN, f"differs from the house's hook, and {why}"
    if block is None:
        return NA, "a hook of this project's own, with no full-run block - nothing to compare"
    old = {}
    for b, commit in shipped.items():
        shipped_block = hook_block(_blob(shared, b))
        if shipped_block:
            old[shipped_block] = commit
    if block in old:
        return STALE, (f"the full-run block as shipped in {old[block]} - re-copy the lines between its "
                       f"markers; the rest is this project's own")
    return DIVERGED, ("the full-run block matches no version the house shipped - an undeclared local "
                      "edit. Record why with a FORKED FROM header, or re-copy the block")


# ------------------------------------------------------------------ the fast list, v25

FAST = "tests.fast"


def classify_fast(project: Path, shared: Path, declared):
    """(verdict, detail) for the project's fast list; (None, None) for no row - the shared runner has no --fast, or
    this project has no tools/run_tests.py for a fast list to choose from."""
    try:
        if b"--fast" not in (shared / "run_tests.py").read_bytes():
            return None, None
    except OSError:
        return None, None
    if FAST in declared:
        return ABSENT, declared[FAST]
    if not (project / "tools" / "run_tests.py").is_file():
        return None, None
    for cfg in [project / CONFIG_NAME, *sorted(project.glob(f"*/{CONFIG_NAME}"))]:
        try:
            tests = json.loads(cfg.read_text(encoding="utf-8-sig")).get("tests")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(tests, dict) and "fast" in tests:
            fast = tests["fast"] if isinstance(tests["fast"], dict) else {}
            return CURRENT, (f"declared in {cfg.relative_to(project).as_posix()}: "
                             f"{len(fast.get('always') or [])} suite(s) every fast check runs")
    return MISSING, ("no 'fast' key under 'tests' - THIS OPENING'S DECISION: declare tests.fast.always, the safety "
                     "suites every push runs, and pushes go on a fast check; or declare 'tests.fast' absent with "
                     "its reason. Until then every push owes a full run")


def run_fast(project: Path, shared: Path, declared):
    v, d = classify_fast(project, shared, declared)
    return [] if v is None else [(FAST, v, d)]


def run_hook(project: Path, shared: Path):
    """The hook's row, or none when the shared folder holds no hook. Kept out of run(), which
    --adopt walks: adopt copies whole files, and the hook may be a project's guard around the block."""
    v, d = classify_hook(project, shared)
    return [] if v is None else [(HOOK, v, d)]


def report(rows, refused=(), stale=()):
    if not rows:
        print("VOID: no tracked scripts found in the shared folder. Is --shared correct?")
        return 2      # could not run, which is not the same as having found a problem
    width = max(len(n) for n, _, _ in rows)
    bad = 0
    for name, verdict, detail in rows:
        flag = "  " if verdict not in FAILING else "! "
        print(f"{flag}{verdict:<9} {name:<{width}}  {detail}")
        if verdict in FAILING:
            bad += 1
    # THE TWO WAYS A DECLARATION ITSELF IS THE FINDING, printed apart from the verdicts
    # because they are facts about the DECLARATION rather than about the file.
    for name, why in refused:
        print(f"! {'REFUSED':<9} {name:<{width}}  {why}")
        bad += 1
    for name in stale:
        print(f"! {'DECL-STALE':<9} {name:<{width}}  declared absent, but this project HAS it "
              f"- the declaration has outlived its reason")
        bad += 1
    print(f"\n{len(rows)} tracked, {bad} needing a decision")
    if bad:
        print("\nSTALE    -> copy the shared file over this project's copy.")
        print("DIVERGED -> either promote the fix to the shared folder (see the four")
        print("            questions in standard-scripts\\README.md) or declare the fork")
        print("            with a '# FORKED FROM ... BECAUSE ...' header.")
        print("MISSING  -> either copy the shared file into this project's tools\\ folder,")
        print("            or declare that it is deliberately not used, with a reason:")
        print("            --absent name.py          (this run only, no reason recorded)")
        print("            verify.config.json        (durable, and a reason is REQUIRED)")
        print("              \"checkers\": {\"declared_absent\": {\"name.py\": \"why\"}}")
        print("            A project holding NONE of them is a project nothing has been")
        print("            propagated to yet - which is a finding on its first day and a")
        print("            decision only once somebody has written down why. Copying it in is")
        print("            an ADOPTION, and that is four edits:")
        for line in ADOPTION_EDITS[2:6]:
            print("          " + line)
        print("REFUSED  -> a config entry with a blank reason. Write the reason, or delete")
        print("            the entry: an empty one reads afterwards exactly like a decision")
        print("            somebody took.")
        print("DECL-STALE -> the file is here after all. Delete the declaration, or the next")
        print("            real change to that file lands behind an exemption nobody rereads.")
        if any(n == HOOK and v in FAILING for n, v, _ in rows):
            print("hooks/pre-push -> its row says what to re-copy: the whole file, or only the lines")
            print("            between its full-run markers where the hook is the project's own.")
            print("            By hand - --adopt never writes a hook.")
        if any(n == FAST and v in FAILING for n, v, _ in rows):
            print("tests.fast -> the opening's decision: add \"fast\": {\"always\": [the safety suites]} under")
            print("            \"tests\" in verify.config.json, or \"checkers\": {\"declared_absent\":")
            print("            {\"tests.fast\": \"why\"}}. Until then every push owes a full run.")
    return 1 if bad else 0


# ---------------------------------------------------------------------------- roster

ROSTER_BEGIN = "<!-- ROSTER:BEGIN -->"
ROSTER_END = "<!-- ROSTER:END -->"
# Markdown emphasis and code ticks are stripped before matching, so the same pattern reads
# both house conventions - `name.py` **v3** and **`name.py` v3** - without either being
# privileged. A roster that has to be written one particular way is a roster somebody
# reformats and silently stops checking.
ROSTER_ROW_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*\.py)\s+v(\d+)")

R_OK, R_WRONG, R_UNLISTED, R_GHOST = "OK", "WRONG", "UNLISTED", "GHOST"
ROSTER_FAILING = {R_WRONG, R_UNLISTED, R_GHOST}


def roster_region(text: str):
    """The delimited list, or None when the markers are missing or inverted.

    None is not an empty roster. It means the document cannot be judged, and the caller
    must report VOID - because a file scanned with no region found looks exactly like a
    file whose roster is perfect.
    """
    a, b = text.find(ROSTER_BEGIN), text.find(ROSTER_END)
    if a == -1 or b == -1 or b < a:
        return None
    return text[a + len(ROSTER_BEGIN):b]


def roster_claims(region: str):
    """{script name: version} as the document CLAIMS it, emphasis and ticks removed."""
    # `*` and the backtick only. NOT the underscore, though markdown treats it as emphasis:
    # it is also half the characters in auto_mode.py, and stripping it renamed every script
    # in the folder - the roster then read as sixteen GHOSTs beside sixteen UNLISTEDs. A
    # normaliser aimed at prose is the wrong normaliser for an identifier.
    flat = re.sub(r"[*`]", "", region)
    return {name: int(v) for name, v in ROSTER_ROW_RE.findall(flat)}


def actual_versions(shared: Path):
    """{script name: version} as each docstring DECLARES it - the authority.

    Only files that carry a CHECKER VERSION count. A helper with none is not something a
    roster is expected to list, and demanding it would make the arm fail on any project
    that keeps an ordinary module beside its checkers.
    """
    out = {}
    for p in sorted(shared.glob("*.py")):
        try:
            v = version_of(p.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        if v is not None:
            out[p.name] = v
    return out


def check_roster(roster: Path, shared: Path):
    """Return (rows, void_reason). Rows are (name, verdict, detail)."""
    try:
        text = roster.read_text(encoding="utf-8")
    except OSError as exc:
        return [], (f"cannot read {roster} - {type(exc).__name__}. A roster that was not "
                    f"opened proves nothing")
    region = roster_region(text)
    if region is None:
        return [], (f"no {ROSTER_BEGIN} / {ROSTER_END} region in {roster.name} - the list "
                    f"cannot be told apart from prose ABOUT past versions")
    claimed, actual = roster_claims(region), actual_versions(shared)
    if not actual:
        return [], f"no script in {shared} declares a CHECKER VERSION - nothing to check against"
    if not claimed:
        return [], (f"the roster region in {roster.name} names no script - an empty region "
                    f"is not an accurate roster, it is an unreadable one")
    rows = []
    for name in sorted(set(claimed) | set(actual)):
        want, got = actual.get(name), claimed.get(name)
        if want is None:
            rows.append((name, R_GHOST, f"roster says v{got}; the folder has no such script"))
        elif got is None:
            rows.append((name, R_UNLISTED, f"the folder has it at v{want}; the roster never "
                                           f"names it"))
        elif got != want:
            rows.append((name, R_WRONG, f"roster says v{got}, the docstring says v{want} - "
                                        f"re-derive the roster, do not edit one number"))
        else:
            rows.append((name, R_OK, ""))
    return rows, None


def roster_report(rows, void_reason, declared: bool):
    """Print the roster block and return its exit code: 0 pass, 1 finding, 2 VOID."""
    if not declared:
        print("\nROSTER  N/A  no roster document given (--roster PATH). The arm did not run;"
              "\n             that is different from having run and found nothing.")
        return 0
    if void_reason:
        print(f"\nROSTER  VOID  {void_reason}")
        return 2
    bad = [r for r in rows if r[1] in ROSTER_FAILING]
    width = max(len(n) for n, _, _ in rows)
    print()
    for name, verdict, detail in rows:
        flag = "  " if verdict not in ROSTER_FAILING else "! "
        print(f"{flag}ROSTER {verdict:<8} {name:<{width}}  {detail}")
    print(f"\n{len(rows)} rostered, {len(bad)} disagreeing with the docstrings")
    if bad:
        print("\nRE-DERIVE THE WHOLE LIST from the docstrings. Editing only the numbers you")
        print("came to change is how this list went stale seven times.")
    return 1 if bad else 0


# ----------------------------------------------------------------------------- adopt

#: v24. WHAT AN ADOPTION TAKES, named in full - printed by --adopt and under MISSING, the two texts
#: a person adopts by. Until v23 they named the copy and a config key; an adoption of 2026-11-05
#: took FOUR edits, and the two only a full run sees were left for it to find - a red full run, a
#: fix, and the whole run again. One numbered line per edit, so each can be ticked off and checked.
ADOPTION_EDITS = (
    "AN ADOPTION IS FOUR EDITS, NOT ONE - every one for a script new to this project, and any",
    "a new version asks for:",
    "  (1) the copy itself, proved byte for byte",
    "  (2) its selftest, in this project's own test runner",
    "  (3) every list here naming the house copies - a census or vocabulary list, say",
    "  (4) its entry point in the config, where this project declares entry points",
    "The last two only a full run sees - so a session that leaves them finds them there, after its commit.",
)


def _git(cwd: Path, *args, data: bytes | None = None):
    """(rc, stdout) of one git command in cwd. Bytes both ways, so no codepage touches them,
    and quotePath off, so a path holding a byte above 0x80 comes back as a path."""
    try:
        r = subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=cwd,
                           input=data, capture_output=True)
    except OSError as exc:
        return 127, f"git could not start - {type(exc).__name__}"
    return r.returncode, r.stdout.decode("utf-8", "replace").strip()


def house_record(shared: Path, name: str):
    """(commit and date, {blob: commit}, refusal) for one shared file.

    The commit is the last one to change the file, and it is named ONLY when the file on disk
    is that path's blob at HEAD: an uncommitted shared copy may be a fix whose tests never ran
    where it was made, which is the one place they are meant to run. The blob map holds every
    version the path has had, renames followed, each keyed to the commit that introduced it -
    the proof that a copy about to be replaced is merely OLD rather than locally edited.
    """
    rc, _ = _git(shared, "rev-parse", "--show-prefix")
    if rc != 0:
        return None, {}, ("the shared folder is in no git repository, so no commit can be named "
                          "and no history can show this copy is merely old")
    rc, at_head = _git(shared, "rev-parse", f"HEAD:./{name}")
    rc2, on_disk = _git(shared, "hash-object", f"--path={name}", "--", name)
    if rc != 0 or rc2 != 0 or at_head != on_disk:
        return None, {}, ("the shared file is not its committed version - uncommitted, so its "
                          "tests may never have run where it was fixed. Commit it there first")
    rc, when = _git(shared, "log", "-1", "--format=%h %cs", "--", name)
    rc2, raw = _git(shared, "log", "--follow", "--no-abbrev", "--format=C %H", "--raw", "--", name)
    if rc != 0 or rc2 != 0 or not when:
        return None, {}, ("git could not read this file's history, so no commit can be named "
                          "and nothing shows this copy is merely old")
    shipped, commit = {}, None
    for line in raw.splitlines():
        if line.startswith("C "):
            commit = line[2:14]            # twelve characters, the house's own short form
        elif line.startswith(":"):
            blob = line.split()[3]
            if blob.strip("0"):
                shipped[blob] = commit     # newest first, so the last write is the introduction
    return when, shipped, None


def adopt(project: Path, shared: Path, declared, write=None) -> int:
    """Copy every STALE script byte for byte, prove each, and run nothing but git.

    Returns 0, or 2 when a copy could not be proved - its old bytes then put back. The caller
    prints the ordinary report afterwards, which owns every other finding and its exit code.
    `write` exists for the selftest, which hands in a writer that corrupts, so the proof is
    seen to fail at least once: a proof that cannot fail is a print statement.
    """
    write = write or (lambda path, data: path.write_bytes(data))
    print("ADOPT - each STALE copy replaced byte for byte from the shared folder, proved by "
          "sha-256;\n        nothing is run but git, to name the commits\n")
    rows = run(project, shared, declared)
    width = max((len(n) for n, _, _ in rows), default=0)
    adopted = refused = forks = 0
    rc = 0
    for name, verdict, detail in rows:
        if verdict in (FORKED, DIVERGED, UNKNOWN):
            flag = "  " if verdict == FORKED else "! "
            print(f"{flag}{'REFUSED':<12} {name:<{width}}  {verdict}, never overwritten - {detail}")
            if verdict == FORKED:
                forks += 1                 # a recorded decision, not a refusal to act on
            else:
                refused += 1
            continue
        if verdict != STALE:
            continue
        local, source = project / "tools" / name, shared / name
        when, shipped, why = house_record(shared, name)
        old = local.read_bytes()
        if why is None:
            rcb, blob = _git(shared, "hash-object", f"--path={name}", "--stdin", data=old)
            origin = shipped.get(blob) if rcb == 0 else None
            if origin is None:
                why = ("STALE, but this copy matches no version the shared folder ever shipped - "
                       "a local edit adopting would destroy. Declare the fork, or promote the fix")
        if why:
            print(f"! {'REFUSED':<12} {name:<{width}}  {why}")
            refused += 1
            continue
        new = source.read_bytes()
        try:
            write(local, new)
            proved = sha(local) == sha(source)
        except OSError:
            proved = False
        if not proved:
            try:
                local.write_bytes(old)
                back = local.read_bytes() == old
            except OSError:
                back = False
            print(f"! {'PROOF FAILED':<12} {name:<{width}}  the bytes on disk are not the shared "
                  f"bytes - " + ("the old copy is put back" if back else
                                 "AND THE OLD COPY COULD NOT BE PUT BACK: check it by hand"))
            rc = 2
            continue
        lv = version_of(old.decode("utf-8", "replace"))
        sv = version_of(new.decode("utf-8", "replace"))
        print(f"  {'ADOPTED':<12} {name:<{width}}  v{lv} -> v{sv}, sha-256 {sha(local)[:16]} = "
              f"shared {sha(source)[:16]}; from house commit {when}, replacing the copy "
              f"shipped in {origin}")
        adopted += 1
    print(f"\n{adopted} adopted, {refused} refused, {forks} declared fork(s) kept. Nothing was run for them but git: their tests "
          f"ran once,\nwhere each was fixed. A config key a new version needs in THIS project is "
          f"the one\nexception - run that script's entry point once against the config, and "
          f"nothing more.\n")
    print("\n".join(ADOPTION_EDITS) + "\n")
    return rc


# -------------------------------------------------------------------------- selftest

def selftest() -> int:
    print("SELFTEST - every verdict must be reachable\n")
    ok = True
    tmp = Path(tempfile.mkdtemp(prefix="check_checkers_selftest_"))
    try:
        shared = tmp / "shared"
        tools = tmp / "proj" / "tools"
        shared.mkdir(parents=True)
        tools.mkdir(parents=True)

        def w(p: Path, body: str):
            p.write_text(body, encoding="utf-8")

        # shared copies, all at v2
        for n in TRACKED:
            w(shared / n, f'"""{n} CHECKER VERSION 2"""\nprint("hi")\n')

        # CURRENT - identical
        shutil.copy(shared / "verify_md.py", tools / "verify_md.py")
        # STALE - local is v1
        w(tools / "verify_code.py", '"""verify_code.py CHECKER VERSION 1"""\nprint("hi")\n')
        # FORKED - declared
        w(tools / "verify_deliverable.py",
          '# FORKED FROM standard-scripts v2 ON 2026-08-20 BECAUSE fixtures are not UTF-8\n'
          '"""verify_deliverable.py CHECKER VERSION 2"""\nprint("changed")\n')
        # DIVERGED - same version, different content, no header
        w(tools / "check_checkers.py",
          '"""check_checkers.py CHECKER VERSION 2"""\nprint("secretly edited")\n')

        rows = dict((n, v) for n, v, _ in run(tmp / "proj", shared, set()))
        expect = {"verify_md.py": CURRENT, "verify_code.py": STALE,
                  "verify_deliverable.py": FORKED, "check_checkers.py": DIVERGED}
        for n, want in expect.items():
            got = rows.get(n)
            good = got == want
            ok &= good
            print(f"  {'OK  ' if good else 'MISS'} {n:<24} expected {want:<9} got {got}")

        # AN ABSENCE, UNDECLARED THEN DECLARED - AND BOTH ARMS ARE REQUIRED, BECAUSE EACH
        # ALONE PASSES A DIFFERENT BROKEN VERSION. Check only the undeclared arm and a
        # blunt "absence always fails" ships, telling a project its considered decision is a
        # finding; check only the declared arm and the v11 defect ships back, because
        # returning ABSENT for both also passes it. The pair is the test.
        (tools / "verify_md.py").unlink()
        got = dict((n, v) for n, v, _ in run(tmp / "proj", shared, set()))["verify_md.py"]
        good = got == MISSING and MISSING in FAILING
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {'undeclared absence':<24} "
              f"expected {MISSING:<9} got {got}, failing={got in FAILING} (want True)")
        rows2 = dict((n, v) for n, v, _ in run(tmp / "proj", shared,
                                               {"verify_md.py": "not needed here"}))
        got = rows2["verify_md.py"]
        good = got == ABSENT and ABSENT not in FAILING
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {'declared absence':<24} "
              f"expected {ABSENT:<9} got {got}, failing={got in FAILING} (want False)")

        ok &= config_selftest(tmp, shared)

        # THE POPULATION ARM: A PROJECT HOLDING NONE OF THEM. This is the shape v11 got
        # wrong and the reason the verdict was split - four of five in-scope projects sat
        # here, each reporting "0 needing a decision" and exiting 0 while printing a row per
        # script telling somebody to declare it. The exit code AND the summary line are both
        # asserted: a code with no denominator behind it is the reading that went unnoticed.
        bare = tmp / "bare"
        (bare / "tools").mkdir(parents=True)
        n_tracked = len([n for n in TRACKED if (shared / n).is_file()])
        for label, declared, want_rc, want_bad in [
                ("holding none, undeclared", set(), 1, n_tracked),
                ("holding none, all declared", set(TRACKED), 0, 0)]:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = report(run(bare, shared, declared))
            text = buf.getvalue()
            summary = f"{n_tracked} tracked, {want_bad} needing a decision"
            good = rc == want_rc and summary in text
            ok &= good
            print(f"  {'OK  ' if good else 'MISS'} {label:<26} rc={rc} (want {want_rc}), "
                  f"summary {'matches' if summary in text else 'MISSING: ' + summary!r}")

        # a run with nothing tracked must be VOID, not a silent pass - and VOID exits 2,
        # because "could not run" is a different fact from "found a problem"
        empty = tmp / "empty"
        empty.mkdir()
        rc = report(run(tmp / "proj", empty, set()))
        good = rc == 2
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {'empty shared folder is VOID':<24} rc={rc} (want 2)")

        # AND THE MIRROR CASE, WHICH REPORTS ITSELF AS A CLEAN RUN RATHER THAN A RED ONE.
        # Driven through main() because that is where the guard sits, and an empty shared
        # folder is not the same failure: there the comparison finds nothing, here it finds
        # the project's own files and every one of them matches.
        selfcmp = tmp / "selfcmp"
        (selfcmp / "tools").mkdir(parents=True)
        for n in [n for n in TRACKED if (shared / n).is_file()][:3]:
            shutil.copyfile(shared / n, selfcmp / "tools" / n)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["--project", str(selfcmp), "--shared", str(selfcmp / "tools")])
        good = rc == 2 and "against itself" in buf.getvalue()
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {'shared == the project OWN tools is VOID':<38} "
              f"rc={rc} (want 2)")

        ok &= roster_selftest(tmp, shared)
        ok &= adopt_selftest(tmp)
        ok &= hook_selftest(tmp)
        ok &= fast_selftest(tmp)
    finally:
        # git writes its objects read-only, which Windows will not delete without help
        cleanup = "onexc" if sys.version_info >= (3, 12) else "onerror"
        shutil.rmtree(tmp, **{cleanup: _writable_then_retry})
    print("\nSELFTEST: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def fast_selftest(tmp: Path) -> bool:
    """v25: the fast list's row - each verdict beside the state that gives another, and the run's exit code through
    main(), since a MISSING row that never reached the exit code would be decoration."""
    import contextlib
    import io
    print("\nSELFTEST - the fast list's row (v25)\n")
    base = tmp / "fastlist"
    shared = base / "shared"
    shared.mkdir(parents=True)
    (shared / "run_tests.py").write_text("# CHECKER VERSION 8\n# --fast\n", encoding="utf-8")
    plain = base / "shared-plain"
    plain.mkdir()
    (plain / "run_tests.py").write_text("# CHECKER VERSION 7\n", encoding="utf-8")
    n = iter(range(100))

    def project(config=None, sub_config=None, runner=True) -> Path:
        p = base / f"p{next(n):02d}"
        (p / "tools").mkdir(parents=True)
        if runner:
            (p / "tools" / "run_tests.py").write_text("# CHECKER VERSION 8\n# --fast\n", encoding="utf-8")
        if config is not None:
            (p / CONFIG_NAME).write_text(json.dumps(config), encoding="utf-8")
        if sub_config is not None:
            (p / "sub").mkdir()
            (p / "sub" / CONFIG_NAME).write_text(json.dumps(sub_config), encoding="utf-8")
        return p

    def verdict(p, sh=shared):
        declared, _ = read_declared_absent(p)
        return classify_fast(p, sh, declared)[0]

    def rc_of(p):
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            rc = report(run_fast(p, shared, read_declared_absent(p)[0]))
        return rc, buf.getvalue()

    no_key = project({"tests": {"suites": []}})
    rows = [
        ("no fast key is MISSING, a decision", verdict(no_key) == MISSING and rc_of(no_key)[0] == 1
         and "OPENING'S DECISION" in rc_of(no_key)[1], verdict(no_key)),
        ("a fast key at the root is CURRENT", verdict(project({"tests": {"fast": {"always": ["guard"]}}})) == CURRENT,
         ""),
        ("a fast key one folder down is CURRENT", verdict(project({}, {"tests": {"fast": {}}})) == CURRENT, ""),
        ("declared absent with a reason is ABSENT",
         verdict(project({"checkers": {"declared_absent": {FAST: "a one-file tool with no suites"}}})) == ABSENT, ""),
        ("a shared runner with no --fast gives no row", verdict(no_key, plain) is None, ""),
        ("a project with no runner gives no row", verdict(project({}, runner=False)) is None, ""),
    ]
    ok = True
    for label, good, got in rows:
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {label:<44} {got}")
    return ok


def config_selftest(tmp: Path, shared: Path) -> bool:
    """The config route, and every arm is a PAIR: the defect, then the wording that fixes it.

    A one-sided suite here ships the opposite bug in every case. Accept a blank reason and
    the reason stops being load-bearing, which is the only thing separating ABSENT from
    MISSING. Refuse a good reason and the durable route is unusable. Ignore a stale
    declaration and an exemption outlives the fact it was written about.
    """
    print("\nSELFTEST - the config route, each arm proved BOTH ways\n")
    ok = True
    seq = iter(range(1, 10_000))

    def project(config_text: str | None, hold: tuple[str, ...] = ()) -> Path:
        """A project holding `hold` in tools/, with the given config (or none at all)."""
        d = tmp / f"cfgproj{next(seq)}"
        (d / "tools").mkdir(parents=True)
        for n in hold:
            shutil.copy(shared / n, d / "tools" / n)
        if config_text is not None:
            (d / CONFIG_NAME).write_bytes(config_text.encode("utf-8"))
        return d

    def cfg(body: str) -> str:
        return '{"checkers": {"declared_absent": {' + body + '}}}'

    trials = [
        ("a config reason DECLARES the absence",
         cfg('"verify_md.py": "no documents in this project"'), ABSENT, [], []),
        ("a BLANK reason is refused, file stays MISSING",
         cfg('"verify_md.py": "   "'), MISSING, ["verify_md.py"], []),
        ("no config at all leaves it MISSING",
         None, MISSING, [], []),
        ("malformed JSON declares NOTHING (absences FAIL, not pass)",
         '{"checkers": {oops', MISSING, ["(the config itself)"], []),
        ("declared_absent of the wrong TYPE declares nothing",
         '{"checkers": {"declared_absent": ["verify_md.py"]}}', MISSING,
         ["(the config itself)"], []),
    ]
    for label, text, want_verdict, want_refused, want_stale in trials:
        d = project(text)
        declared, refused = read_declared_absent(d)
        verdict = dict((n, v) for n, v, _ in run(d, shared, declared))["verify_md.py"]
        stale = stale_declarations(d, shared, declared)
        good = (verdict == want_verdict
                and [n for n, _ in refused] == want_refused
                and stale == want_stale)
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {label:<48} {verdict:<8} "
              f"refused={[n for n, _ in refused]} stale={stale}")

    # THE OTHER DIRECTION, and it is the arm a maintainer would leave out: the project HAS
    # the file the config says it does not. Proved against its own clean twin, so a check
    # that reported DECL-STALE for everything would fail here rather than look thorough.
    for label, hold, want in [("declared absent but PRESENT is DECL-STALE",
                               ("verify_md.py",), ["verify_md.py"]),
                              ("declared absent and genuinely gone is NOT", (), [])]:
        d = project(cfg('"verify_md.py": "no documents in this project"'), hold=hold)
        declared, _ = read_declared_absent(d)
        stale = stale_declarations(d, shared, declared)
        good = stale == want
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {label:<48} stale={stale} (want {want})")

    # AND BOTH FINDINGS MUST REACH THE EXIT CODE, or they are decoration on a green run.
    for label, refused, stale, want_rc in [
            ("a refusal alone fails the run", [("x.py", "no reason")], [], 1),
            ("a stale declaration alone fails the run", [], ["x.py"], 1),
            ("neither, and the run passes", [], [], 0)]:
        d = project(cfg('"verify_md.py": "no documents in this project"'))
        declared, _ = read_declared_absent(d)
        rows = run(d, shared, dict.fromkeys(
            [n for n in TRACKED if (shared / n).is_file()], "declared for this arm"))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = report(rows, refused, stale)
        good = rc == want_rc
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {label:<48} rc={rc} (want {want_rc})")

    # A BYTE-ORDER MARK IS NOT A MALFORMED CONFIG. PowerShell writes one by default, so a
    # config created the most obvious way on this platform must still declare.
    d = tmp / "cfgbom"
    (d / "tools").mkdir(parents=True)
    (d / CONFIG_NAME).write_bytes(b"\xef\xbb\xbf" + cfg(
        '"verify_md.py": "no documents in this project"').encode("utf-8"))
    declared, refused = read_declared_absent(d)
    good = declared.get("verify_md.py") == "no documents in this project" and not refused
    ok &= good
    print(f"  {'OK  ' if good else 'MISS'} {'a UTF-8 BOM still parses and declares':<48} "
          f"declared={list(declared)} refused={[n for n, _ in refused]}")
    return ok


def roster_selftest(tmp: Path, shared: Path) -> bool:
    """Every roster verdict reachable, and each defect reproduced BEFORE its good arm.

    A check whose first run passes is not built correctly, so each row here is written as
    a pair: the wording that broke this house, then the wording that fixes it.
    """
    print("\nSELFTEST - the roster arm, each defect reproduced then fixed\n")
    ok = True
    names = sorted(actual_versions(shared))          # every fixture script sits at v2
    listed = " · ".join(f"**`{n}`** v2" for n in names)

    def doc(body: str) -> Path:
        p = tmp / f"roster{next(_ROSTER_SEQ)}.md"
        p.write_text(body, encoding="utf-8")
        return p

    def wrapped(rows: str) -> str:
        return (f"# Changelog\n\nProse ABOUT versions: `{names[0]}` stood at v99 once.\n\n"
                f"{ROSTER_BEGIN}\n{rows}\n{ROSTER_END}\n\nMore prose, `{names[1]}` v98.\n")

    # The prose above and below the region names two scripts at versions nothing carries.
    # If the region is ever ignored, the good arm below goes red and says so.
    def verdicts(body: str):
        rows, void = check_roster(doc(body), shared)
        return {n: v for n, v, _ in rows}, void

    trials = [
        ("a wrong version is WRONG",
         wrapped(listed.replace("v2", "v1", 1)), R_WRONG, names[0]),
        ("a script the roster omits is UNLISTED",
         wrapped(" · ".join(f"**`{n}`** v2" for n in names[1:])), R_UNLISTED, names[0]),
        ("a script the folder lacks is GHOST",
         wrapped(listed + " · **`no_such_script.py`** v3"), R_GHOST, "no_such_script.py"),
    ]
    for label, body, want, subject in trials:
        got, void = verdicts(body)
        bad_ok = void is None and got.get(subject) == want
        good, gvoid = verdicts(wrapped(listed))
        good_ok = gvoid is None and set(good.values()) == {R_OK}
        both = bad_ok and good_ok
        ok &= both
        print(f"  {'OK  ' if both else 'MISS'} {label:<40} defect={got.get(subject)} "
              f"(want {want}), clean={'all OK' if good_ok else good}")

    # VOID, NOT PASS. An undelimited file is the dangerous one: it looks like a document
    # with a perfect roster, and every verdict it could have produced is simply absent.
    for label, body in [("no region markers is VOID", "# Changelog\n\n" + listed + "\n"),
                        ("an empty region is VOID",
                         f"# C\n\n{ROSTER_BEGIN}\nnothing here\n{ROSTER_END}\n")]:
        _, void = verdicts(body)
        good = void is not None
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {label:<40} void={bool(void)} (want True)")

    # The N/A arm must not be mistaken for a pass by the reader OR by the exit code.
    rc_na = roster_report([], None, declared=False)
    rc_void = roster_report([], "reason", declared=True)
    good = (rc_na, rc_void) == (0, 2)
    ok &= good
    print(f"  {'OK  ' if good else 'MISS'} {'N/A exits 0, VOID exits 2':<40} "
          f"got {rc_na}, {rc_void}")
    return ok


_ROSTER_SEQ = iter(range(1, 10_000))


def _writable_then_retry(func, path, _exc):
    """rmtree's error hook: clear the read-only bit git gives its objects, then try once more."""
    with contextlib.suppress(OSError):
        os.chmod(path, stat.S_IWRITE)
        func(path)


def adopt_selftest(tmp: Path) -> bool:
    """--adopt, every case written before the code and read red against v19 first.

    THE SHARED FOLDER HERE IS A REAL GIT REPOSITORY, because two of the guards are git facts -
    the commit a copy comes from, and whether the copy it replaces is a version the shared
    folder ever shipped. A fixture that faked them would prove the fake.
    """
    print("\nSELFTEST - --adopt, every case written red first\n")
    ok = True
    house = tmp / "house"
    shared = house / "standard-scripts"
    shared.mkdir(parents=True)

    def git(*args) -> str:
        r = subprocess.run(["git", "-c", "user.name=selftest",
                            "-c", "user.email=selftest@example.invalid",
                            "-c", "core.autocrlf=false", *args], cwd=house, capture_output=True)
        return r.stdout.decode("utf-8", "replace").strip()

    def body(name: str, v: int, extra: str = "") -> bytes:
        return f'"""{name} CHECKER VERSION {v}"""\nprint("v{v}"){extra}\n'.encode("utf-8")

    names = ["verify_code.py", "verify_md.py", "verify_refs.py", "verify_deliverable.py",
             "run_tests.py", "house_common.py", "check_checkers.py", "cycle_evidence.py"]
    git("init", "-q")
    commits = []
    for v in (1, 2):
        for n in names:
            (shared / n).write_bytes(body(n, v))
        git("add", "-A")
        git("commit", "-q", "-m", f"v{v}")
        commits.append(git("rev-parse", "--short=7", "HEAD"))
    c2 = commits[1]
    # AN UNCOMMITTED v3 of one file: the session that fixed it may never have run its tests
    (shared / "cycle_evidence.py").write_bytes(body("cycle_evidence.py", 3))

    seq = iter(range(1, 100))

    def project(files: dict, config: str | None = None) -> Path:
        d = tmp / f"adoptproj{next(seq)}"
        (d / "tools").mkdir(parents=True)
        for n, b in files.items():
            (d / "tools" / n).write_bytes(b)
        if config is not None:
            (d / CONFIG_NAME).write_bytes(config.encode("utf-8"))
        return d

    def drive(argv):
        """(rc, stdout) of main(argv). An option v19 lacks reads as a crash, never as a pass."""
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                rc = main(argv)
        except SystemExit as exc:
            rc = f"exit {exc.code}"
        except Exception as exc:          # noqa: BLE001 - a crash is a MISS, reported as one
            rc = f"crash {type(exc).__name__}"
        return rc, buf.getvalue()

    def check(label: str, good: bool, got: str = ""):
        nonlocal ok
        ok &= bool(good)
        print(f"  {'OK  ' if good else 'MISS'} {label:<62} {got}")

    def says(out: str, *needles: str) -> bool:
        return any(all(n in line for n in needles) for line in out.splitlines())

    # ONE PROJECT HOLDING EVERY SHAPE AT ONCE, so a guard that leaks reaches a file it must not
    forked = (b"# FORKED FROM standard-scripts v1 ON 2026-10-15 BECAUSE a local need\n"
              + body("verify_md.py", 1))
    mixed = {"verify_code.py": body("verify_code.py", 1),                 # STALE, shipped
             "verify_md.py": forked,                                       # FORKED
             "verify_refs.py": body("verify_refs.py", 2, "  # edit"),      # DIVERGED, same v
             "verify_deliverable.py": body("verify_deliverable.py", 3),    # DIVERGED, ahead
             "run_tests.py": body("run_tests.py", 1, "  # a local fix"),   # STALE, never shipped
             "house_common.py": body("house_common.py", 2),                # CURRENT
             "cycle_evidence.py": body("cycle_evidence.py", 1)}            # STALE, shared dirty
    d = project(mixed)
    tools = d / "tools"
    # EVERY PROCESS STARTED DURING THE RUN IS RECORDED: "runs nothing else" is a claim to test
    calls = []
    real_popen, real_system = subprocess.Popen, os.system

    class Recorder(real_popen):
        def __init__(self, args, *a, **k):
            first = args[0] if isinstance(args, (list, tuple)) else str(args).split()[0]
            calls.append(Path(str(first)).stem.lower())
            super().__init__(args, *a, **k)

    subprocess.Popen = Recorder
    os.system = lambda *a, **k: calls.append("os.system") or 1
    try:
        rc, out = drive(["--adopt", "--project", str(d), "--shared", str(shared)])
    finally:
        subprocess.Popen, os.system = real_popen, real_system
    same = lambda n, b: (tools / n).read_bytes() == b                       # noqa: E731
    check("a STALE copy the house shipped is ADOPTED, byte for byte",
          same("verify_code.py", (shared / "verify_code.py").read_bytes()), f"rc={rc}")
    check("its line names the house commit and the proved sha-256",
          says(out, "ADOPTED", "verify_code.py", c2, sha(shared / "verify_code.py")[:16]))
    check("FORKED is refused and never overwritten",
          same("verify_md.py", forked) and says(out, "REFUSED", "verify_md.py"))
    check("DIVERGED at the same version is refused, never overwritten",
          same("verify_refs.py", mixed["verify_refs.py"]) and says(out, "REFUSED", "verify_refs.py"))
    check("DIVERGED ahead of the shared copy is refused, never overwritten",
          same("verify_deliverable.py", mixed["verify_deliverable.py"])
          and says(out, "REFUSED", "verify_deliverable.py"))
    check("STALE carrying a local edit no version ever shipped is refused",
          same("run_tests.py", mixed["run_tests.py"]) and says(out, "REFUSED", "run_tests.py"))
    check("STALE whose shared file is not its committed one is refused",
          same("cycle_evidence.py", mixed["cycle_evidence.py"])
          and says(out, "REFUSED", "cycle_evidence.py"))
    check("CURRENT is left alone and MISSING is not created",
          same("house_common.py", mixed["house_common.py"])
          and not (tools / "check_checkers.py").exists())
    check("the run ends on the ordinary report, its findings intact",
          rc == 1 and "8 tracked, 5 needing a decision" in out, f"rc={rc}")
    check("nothing but git was started", bool(calls) and set(calls) == {"git"},
          f"started={sorted(set(calls))}")

    # A PROJECT WHOSE ONLY FINDINGS WERE STALE ENDS GREEN - the reading a project opens on
    clean = [n for n in names if n not in ("check_checkers.py", "cycle_evidence.py")]
    d2 = project({n: body(n, 1) for n in clean}, config=json.dumps({"checkers": {
        "declared_absent": {"check_checkers.py": "selftest", "cycle_evidence.py": "selftest"}}}))
    rc2, out2 = drive(["--adopt", "--project", str(d2), "--shared", str(shared)])
    check("only STALE findings: all adopted, the run exits 0",
          rc2 == 0 and "6 adopted" in out2 and "8 tracked, 0 needing a decision" in out2
          and all((d2 / "tools" / n).read_bytes() == (shared / n).read_bytes() for n in clean),
          f"rc={rc2}")

    # v24: AN ADOPTION IS FOUR EDITS, AND BOTH TEXTS A PERSON ADOPTS BY MUST NAME EACH. An
    # adoption of 2026-11-05 took four - the copy, its selftest, the project's list of house
    # copies and a config entry point - and the text named the first, so the two only a full run
    # sees were left for it to find: a red full run, a fix, and the whole run again. One line per
    # edit, numbered, so a reader can tick them off and a check can find each one.
    four = (("(1)", "copy"), ("(2)", "selftest"), ("(3)", "house copies"), ("(4)", "entry point"))
    check("the adoption text names the four edits of 2026-11-05's adoption",
          all(says(out2, *n) for n in four), f"{sum(says(out2, *n) for n in four)} of 4")
    check("...and MISSING's guidance names the same four",
          all(says(out, *n) for n in four), f"{sum(says(out, *n) for n in four)} of 4")

    # THE PROOF MUST BE ABLE TO FAIL, or it is a print statement. A writer that corrupts the
    # copy is caught, and the old bytes are put back rather than left half-adopted.
    d3 = project({"verify_code.py": body("verify_code.py", 1)})
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc3 = adopt(d3, shared, {}, write=lambda p, b: p.write_bytes(b + b"#"))
    except Exception as exc:              # noqa: BLE001
        rc3 = f"crash {type(exc).__name__}"
    check("a copy that does not prove equal is PUT BACK, exit 2",
          rc3 == 2 and "PROOF FAILED" in buf.getvalue()
          and (d3 / "tools" / "verify_code.py").read_bytes() == body("verify_code.py", 1),
          f"rc={rc3}")

    # NO REPOSITORY BEHIND THE SHARED FOLDER: no commit can be named, so nothing is adopted
    plain = tmp / "plain" / "standard-scripts"
    plain.mkdir(parents=True)
    for n in names:
        (plain / n).write_bytes(body(n, 2))
    d4 = project({"verify_code.py": body("verify_code.py", 1)})
    saved = os.environ.get("GIT_CEILING_DIRECTORIES")
    os.environ["GIT_CEILING_DIRECTORIES"] = str(tmp)
    try:
        rc4, out4 = drive(["--adopt", "--project", str(d4), "--shared", str(plain)])
    finally:
        if saved is None:
            os.environ.pop("GIT_CEILING_DIRECTORIES", None)
        else:
            os.environ["GIT_CEILING_DIRECTORIES"] = saved
    check("no repository behind the shared folder: nothing adopted",
          rc4 == 1 and says(out4, "REFUSED", "verify_code.py")
          and (d4 / "tools" / "verify_code.py").read_bytes() == body("verify_code.py", 1),
          f"rc={rc4}")

    # IT RUNS NOTHING ELSE, SO IT TAKES NOTHING ELSE - and the self-comparison guard still holds
    d5 = project({"verify_code.py": body("verify_code.py", 1)})
    rc5, out5 = drive(["--adopt", "--roster", str(tmp / "r.md"),
                       "--project", str(d5), "--shared", str(shared)])
    check("--adopt with --roster is VOID and writes nothing",
          rc5 == 2 and "runs nothing else" in out5
          and (d5 / "tools" / "verify_code.py").read_bytes() == body("verify_code.py", 1),
          f"rc={rc5}")
    d6 = project({"verify_code.py": body("verify_code.py", 1)})
    rc6, out6 = drive(["--adopt", "--project", str(d6), "--shared", str(d6 / "tools")])
    check("--adopt against the project's OWN tools is VOID, writes nothing",
          rc6 == 2 and "against itself" in out6
          and (d6 / "tools" / "verify_code.py").read_bytes() == body("verify_code.py", 1),
          f"rc={rc6}")
    return ok


def hook_selftest(tmp: Path) -> bool:
    """v21: the hooks/pre-push row, one case per shape a project carries - read red against v20 first.

    v20 printed no hook row at all, so every case MISSES there. Driven through main() and literals
    only, so a copy without the row reads MISS rather than crashing. The house is a real git
    repository holding two committed versions of the hook, because STALE is a fact about its history.
    """
    print("\nSELFTEST - the hooks/pre-push row, every shape a project carries\n")
    ok = True
    house = tmp / "hookhouse"
    shared = house / "standard-scripts"
    (shared / "hooks").mkdir(parents=True)

    def git(*args) -> str:
        r = subprocess.run(["git", "-c", "user.name=selftest", "-c", "user.email=selftest@example.invalid",
                            "-c", "core.autocrlf=false", *args], cwd=house, capture_output=True)
        return r.stdout.decode("utf-8", "replace").strip()

    def block(n: int, extra: bytes = b"") -> bytes:
        return (b"# >>> THE FULL RUN AT THE PUSH - one block\necho v%d\n" % n + extra
                + b"# <<< THE FULL RUN AT THE PUSH\n")

    head = b"#!/bin/sh\n# the house's own branch guard\nrefs=$(cat)\n"
    own = b"#!/bin/sh\n# a project's own guard, its own override\nrefs=$(cat)\n"
    versions = [head + block(1) + b"exit 0\n", head + block(2) + b"exit 0\n"]
    git("init", "-q")
    commits = []
    for v in versions:
        (shared / "hooks" / "pre-push").write_bytes(v)
        git("add", "-A")
        git("commit", "-q", "-m", "hook")
        commits.append(git("rev-parse", "--short=7", "HEAD"))
    plain = tmp / "hookplain" / "standard-scripts"
    (plain / "hooks").mkdir(parents=True)
    (plain / "hooks" / "pre-push").write_bytes(versions[1])
    fork = b"# FORKED FROM standard-scripts v1 ON 2026-10-22 BECAUSE a local need\n"

    seq = iter(range(1, 100))

    def drive(hook: bytes | None, where: Path = shared, adopt: bool = False):
        """(verdict, detail, rc, the hook's bytes afterwards) of one project through main()."""
        d = tmp / f"hookproj{next(seq)}"
        (d / "tools").mkdir(parents=True)
        f = d / "tools" / "hooks" / "pre-push"
        if hook is not None:
            f.parent.mkdir()
            f.write_bytes(hook)
        buf = io.StringIO()
        saved = os.environ.get("GIT_CEILING_DIRECTORIES")
        if where != shared:
            os.environ["GIT_CEILING_DIRECTORIES"] = str(tmp)
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                rc = main([*(["--adopt"] if adopt else []), "--project", str(d), "--shared", str(where)])
        except SystemExit as exc:
            rc = f"exit {exc.code}"
        except Exception as exc:          # noqa: BLE001 - a crash is a MISS, reported as one
            rc = f"crash {type(exc).__name__}"
        finally:
            if saved is None:
                os.environ.pop("GIT_CEILING_DIRECTORIES", None)
            else:
                os.environ["GIT_CEILING_DIRECTORIES"] = saved
        row = next((ln[2:] for ln in buf.getvalue().splitlines() if " hooks/pre-push " in f" {ln[2:]} "), "")
        parts = row.split(None, 2)
        return (parts[0] if parts else None, parts[2] if len(parts) > 2 else "", rc,
                f.read_bytes() if f.is_file() else None)

    cases = [
        ("no hook in the project", None, shared, "N/A", 0, ""),
        ("the house's hook, byte for byte", versions[1], shared, "CURRENT", 0, ""),
        ("the house's hook as it shipped before", versions[0], shared, "STALE", 1, commits[0]),
        ("its own guard around the house's block", own + block(2) + b"exit 0\n", shared, "CURRENT", 0, "own"),
        ("its own guard around an older house block", own + block(1) + b"exit 0\n", shared, "STALE", 1,
         "markers"),
        ("a block matching nothing shipped", own + block(2, b"echo edited\n") + b"exit 0\n", shared,
         "DIVERGED", 1, ""),
        ("...the same under a FORKED FROM header", fork + own + block(2, b"echo edited\n") + b"exit 0\n",
         shared, "FORKED", 0, ""),
        ("a hook of its own with no block", own + b"exit 0\n", shared, "N/A", 0, "own"),
        ("a begin marker with no end", own + block(2).split(b"# <<<")[0], shared, "UNKNOWN", 1, ""),
        ("a marker quoted inside a comment line is prose",
         own + b"# the house's block ends at its '# <<< THE FULL RUN AT THE PUSH' line\n" + block(2) + b"exit 0\n",
         shared, "CURRENT", 0, "own"),
        ("an older block, no history behind the house", own + block(1) + b"exit 0\n", plain, "UNKNOWN", 1, ""),
    ]
    for label, hook, where, want, want_rc, needle in cases:
        verdict, detail, rc, _ = drive(hook, where)
        good = verdict == want and rc == want_rc and needle in detail
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {label:<48} expected {want:<8} got {verdict} rc={rc}"
              + ("" if needle in detail else f", detail lacks {needle!r}"))

    # --adopt COPIES WHOLE FILES, AND A WHOLE COPY OVER A COMBINED HOOK DELETES THAT PROJECT'S OWN GUARD
    combined = own + block(1) + b"exit 0\n"
    verdict, _, rc, after = drive(combined, shared, adopt=True)
    good = after == combined and verdict == "STALE"
    ok &= good
    print(f"  {'OK  ' if good else 'MISS'} {'--adopt never writes the hook':<48} "
          f"{'untouched' if after == combined else 'WRITTEN'}, row {verdict}, rc={rc}")
    return ok


def main(argv=None):
    p = argparse.ArgumentParser(description="Compare this project's checker copies "
                                            "against the shared standard scripts.")
    p.add_argument("--shared", default=str(SHARED_DEFAULT),
                   help="the shared standard-scripts folder")
    p.add_argument("--project", default=".", help="project root (expects a tools/ folder)")
    p.add_argument("--absent", default="",
                   help="comma-separated scripts this project deliberately does not use, "
                        "for THIS run. For a standing decision put them in "
                        "verify.config.json under checkers.declared_absent, where a reason "
                        "is required")
    p.add_argument("--roster", default="",
                   help="a document listing the scripts and their versions, checked "
                        "against the docstrings between its ROSTER:BEGIN/END markers")
    p.add_argument("--adopt", action="store_true",
                   help="IT WRITES: copy every STALE script from the shared folder over this "
                        "project's copy, byte for byte, and prove each sha-256. FORKED and "
                        "DIVERGED are refused and never overwritten; nothing is run but git")
    p.add_argument("--selftest", action="store_true")
    args = p.parse_args(argv)
    if args.selftest:
        return selftest()
    project, shared = Path(args.project), Path(args.shared)
    # STANDING INSIDE THE SHARED FOLDER IS NOT AN UNPROPAGATED PROJECT, AND THE TWO
    # PRODUCE THE SAME OUTPUT. With --project defaulting to the CWD, running this from
    # within standard-scripts/ resolves the project root to the shared folder itself,
    # which has no tools/ - so every tracked checker reports MISSING and the run exits 1.
    # That is indistinguishable from a real finding about a project nothing has reached.
    # Measured 2026-09-22: a repository whose own checkers were all present and current
    # reported "13 tracked, 13 needing a decision" from in here and "13 tracked, 0 needing
    # a decision" from one directory up. VOID rather than a verdict: the cost is not the
    # false red but the habit it teaches, because a reader who learns that 13 MISSING is
    # normal will read a real 13 MISSING the same way.
    if not (project / "tools").is_dir():
        pr, sh = project.resolve(), shared.resolve()
        if pr == sh or sh in pr.parents or pr in sh.parents:
            print("VOID - the project root resolved to the SHARED scripts folder, or to a")
            print("       parent or child of it, and it holds no tools/ directory:")
            print(f"         project : {pr}")
            print(f"         shared  : {sh}")
            print("       Every tracked checker would report MISSING, which is not a")
            print("       finding about a project - it is this command run from the wrong")
            print("       directory. Run it from the project root, or pass --project.")
            return 2
    # AND THE MIRROR OF THAT GUARD, WHICH IS THE DANGEROUS DIRECTION BECAUSE IT READS AS A
    # CLEAN RUN RATHER THAN A RED ONE. default_shared() walks up from THIS FILE looking for
    # the shared folder and, finding none, falls back to the file's own directory - which is
    # the project's own tools/. Every comparison then runs a file AGAINST ITSELF, so every
    # installed checker reports CURRENT and nothing can be STALE, DIVERGED or MISSING.
    # WHY IT IS NOT COVERED BY 'empty shared folder is VOID': there the comparison finds
    # nothing and says so; here it finds the project's own files and every one of them
    # matches, which is the answer the reader was hoping for.
    # AND IT BITES EXACTLY WHERE THE HOUSE SENDS YOU. The drift verdict is supposed to be
    # taken from a FRESH CLONE, because the installing machine compares a copy with itself -
    # and a clone is normally made somewhere else entirely, which is precisely where the
    # walk-up cannot reach the shared folder. So the reading meant to be trustworthy is the
    # one most likely to be void. Measured 2026-09-22: one commit read "9 tracked, 0 needing
    # a decision" through a clone in a temp directory and "13 tracked, 0 needing a decision"
    # beside the shared folder. THE DENOMINATOR WAS THE ONLY THING THAT GAVE IT AWAY - every
    # row said CURRENT and no row said anything was wrong.
    if (project / "tools").resolve() == shared.resolve():
        print("VOID - the shared folder resolved to this project's OWN tools/ directory, so")
        print("       every comparison would be a file against itself and every checker")
        print("       would report CURRENT whatever its real state:")
        print(f"         project : {project.resolve()}")
        print(f"         shared  : {shared.resolve()}")
        print("       Walking up from this script found no 'standard-scripts' folder. That")
        print("       is normal in a FRESH CLONE taken outside the tree that holds it, which")
        print("       is the very place a drift verdict is supposed to be read.")
        print("       Pass --shared PATH, or set HOUSE_SCRIPTS_DIR.")
        return 2
    # A UNION, AND THE CONFIG IS READ FIRST SO A COMMAND-LINE NAME CANNOT ERASE ITS REASON.
    # The config is the standing decision; --absent adds to it for one run. Neither
    # overrides the other, because an override would let a hurried run silence a recorded
    # decision without anybody seeing which one was in force.
    declared, refused = read_declared_absent(project)
    for s in args.absent.split(","):
        name = s.strip()
        if name:
            declared.setdefault(name, CLI_REASON)
    stale = stale_declarations(project, shared, declared)
    # ADOPTION SITS BEHIND BOTH VOID GUARDS ABOVE, so it can never copy a project's own file
    # over itself, and it ends on the ordinary report, which owns every other finding.
    if args.adopt:
        if args.roster:
            print("VOID - --adopt runs nothing else, so it does not take --roster. Run the")
            print("       roster arm on its own, before or after.")
            return 2
        rc_adopt = adopt(project, shared, declared)
        return max(report(run(project, shared, declared) + run_hook(project, shared)
                          + run_fast(project, shared, declared), refused, stale), rc_adopt)
    rc = report(run(project, shared, declared) + run_hook(project, shared) + run_fast(project, shared, declared),
                refused, stale)
    rows, void = ([], None) if not args.roster else check_roster(Path(args.roster), shared)
    rc_roster = roster_report(rows, void, declared=bool(args.roster))
    # The WORSE code wins, and 2 > 1 > 0 orders them correctly already: "the instrument
    # could not look" must never be absorbed into "it looked and found nothing".
    return max(rc, rc_roster)


if __name__ == "__main__":
    sys.exit(main())
