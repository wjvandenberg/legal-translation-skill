# -*- coding: utf-8 -*-
"""test_start_check.py - phase 4, step 1: skill Step 1a tests what a session can do, never where it runs
(PLAN-4-publish.md; PLAN-2-step-b.md section 3.23; register F59; Wouter's words of 2026-12-09).

WHY. Until phase 4 skill Step 1a looked for signs of one host - an application block, a family of tools - that a new
route no longer shows, so nine of nine operators decided it by hand and none told the user. What the skill needs is
three capabilities, and each can be tested. What each arm asserts, on both trees:

  A  the step: the three tests, the one line when all pass, the stop when one is missing, no silent decision
  B  nothing else in either tree still sends an operator to look for a mode - every tracked file read, n of N printed
  C  THE DISCIPLINE IS WHOLE: every sentence of the old safeguard and the old default that names no mode is still in
     SKILL.md word for word, taken from a PINNED commit and never typed here; those that named one are each matched by
     a sentence that asks the same of every session
  D  the step's own commands, read out of the document and run: a folder that persists passes, and one that is gone
     when the second command runs FAILS - acceptance (b)'s mechanical half
  E  the diligence audit: `workspace` PASS, `chat` a FAIL and exit 2 on a workdir that is otherwise clean, nothing
     declared a WARN, the retired values refused

WHAT IT CANNOT SHOW: that an operator obeys the stop, or that a cloud session finishes and hands over the file. Only
a run in the Claude app shows those (PLAN-4-publish.md, section 4).

    uv run --with lxml python tests/test_start_check.py
    uv run --with lxml python tests/test_start_check.py --ref 3ed7e10     # RED FIRST: the trees as main had them
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
OLD = "3ed7e10"          # main before this step: the safeguard's old words are read from here
TREES = ("uk", "us")
ap = argparse.ArgumentParser()
ap.add_argument("--ref", default=None, help="read the trees from a commit instead of the working folder")
args = ap.parse_args()
TMP = Path(tempfile.mkdtemp(prefix="start-check-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
FAIL, CHECKED = [], 0


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def git(*a):
    return subprocess.run(["git", "-c", "core.quotePath=false", *a], cwd=ROOT, capture_output=True, check=True).stdout


def flat(s):
    return re.sub(r"\s+", " ", s)


# ---- the trees under test ----------------------------------------------------------------------------------------
BASE = ROOT
if args.ref:
    BASE = TMP / "ref"
    for p in git("ls-tree", "-r", "--name-only", "-z", args.ref, "--", *TREES).decode("utf-8").split("\0"):
        if p:
            (BASE / p).parent.mkdir(parents=True, exist_ok=True)
            (BASE / p).write_bytes(git("show", f"{args.ref}:{p}"))


def tracked(tree):
    src = git("ls-tree", "-r", "--name-only", "-z", args.ref, "--", tree) if args.ref else \
        git("ls-files", "-z", "--", tree)
    return [p for p in src.decode("utf-8").split("\0") if p]


def text(rel):
    return (BASE / rel).read_bytes().decode("utf-8")


def find_bash():
    """Git's own bash, never Windows' WSL launcher of the same name."""
    if os.name != "nt":
        return shutil.which("bash")
    exe = shutil.which("git")
    for up in Path(exe).resolve().parents if exe else ():
        for rel in ("bin/bash.exe", "usr/bin/bash.exe"):
            if (up / rel).is_file():
                return str(up / rel)
    return None


# ---- A, the step ---------------------------------------------------------------------------------------------------
STEP = "skill-docs/01-setup-and-extract.md"
NEEDLES = [
    ("the heading", "#### Step 1a — Test what this session can do — MANDATORY"),
    ("tested, never inferred", "**Test each one; never infer it**"),
    ("capability 1, a shell", "**1. A shell that runs the scripts.**"),
    ("capability 2, a folder that persists", "**2. A working folder that persists.**"),
    ("capability 3, a way to hand over", "**3. A way to hand over the finished `.docx`.**"),
    ("a send or download tool counts as fully as a folder",
     "a session with no computer folder attached passes on that tool alone"),
    ("the one line the user reads, SKILL.md's own, after the tests", "posted now and not before: **\"Understanding of skill discipline is confirmed, now initiating translation process.\"**"),
    ("and nothing about the tests themselves", "**All three pass: go on, and tell the user nothing about the tests.**"),
    ("the stop", "**One missing: STOP.**"),
    ("the message to the user", "> I cannot translate this document in this session: it has no"),
    ("never in the chat instead", "**Never translate in the chat instead: not a part, not a sample, not \"for now\".**"),
    ("never silently", "**And never decide this silently, either way:**"),
    ("the task list of the eleven steps", "make the list now, the eleven steps, one entry each"),
    ("the compliance check asks for it", "- [ ] **Step 1a:** you tested all three"),
]
for tree in TREES:
    print(f"\nA - {tree}: the step says it")
    t = flat(text(f"{tree}/{STEP}"))
    for name, needle in NEEDLES:
        ok(f"{tree}: {name}", flat(needle) in t)
    sk = flat(text(f"{tree}/SKILL.md"))
    ok(f"{tree}: SKILL.md sends the operator to the three tests at session start, with the stop",
       "**At session start, you MUST run the three tests of `skill-docs/01-setup-and-extract.md` Step 1a**" in sk
       and "where one is missing you STOP with that step's message" in sk)
    ok(f"{tree}: and SKILL.md alone stops a session that cannot even open the step document",
       "has failed the first test: say so to the user, and stop.**" in sk)
    ok(f"{tree}: one wording of the line: the step's is SKILL.md's, posted once the tests have passed",
       "once Step 1a's three tests have passed, and never where one failed — post a single short confirmation line in "
       "chat: **\"Understanding of skill discipline is confirmed, now initiating translation process.\"**" in sk)
    ok(f"{tree}: the second line of 2026-12-15 is gone from both files", "Session check passed" not in t + sk)
    v = flat(text(f"{tree}/skill-docs/10-repack-and-validate.md"))
    ok(f"{tree}: the audit's report is never shown to the user",
       "**The report is for you, not for the user: never paste it or summari" in v)
    ok(f"{tree}: skill Step 11a's command passes --mode workspace", "--mode workspace" in v)

# ---- B, no mode left -----------------------------------------------------------------------------------------------
MODE = re.compile(r"(chat|cowork)[- ]mode|mcp__cowork__|application_details|using Claude Chat|--mode cowork"
                  r"|(?-i:in Chat\b)|no auto-managed", re.I)
print("\nB - no file of either tree sends an operator to look for a mode")
ok("the control: the pattern fires on the old step", len(MODE.findall(
    git("show", f"{OLD}:uk/{STEP}").decode("utf-8"))) >= 8)
for tree in TREES:
    files = tracked(tree)
    read, hits = 0, []
    for p in files:
        body = text(p)
        read += 1
        hits += [f"{p}:{i}" for i, ln in enumerate(body.splitlines(), 1) if MODE.search(ln)]
    ok(f"{tree}: {read} of {len(files)} tracked files read, none names a mode", read == len(files) > 100 and not hits,
       ", ".join(hits[:14]))

# ---- C, the discipline ---------------------------------------------------------------------------------------------
NAMES_A_MODE = re.compile(r"chat|cowork|workspace folder", re.I)
# each old sentence that named a mode -> what must stand in its place, asking the same of every session
SAME_ASK = [
    "**No session relaxes the discipline.**",
    "the same 11 steps, the same `paragraphs.json` checkpoint, the same per-batch validator, and the same mandatory "
    "reading order all apply identically",
    "Do not ask whether shortcuts are acceptable in this session — they are not.",
    "This skill is designed assuming a working folder where `paragraphs.json`, `final/word/document.xml`, and the "
    "`.validate-state.json` checkpoint are real files persisted between steps.",
    "**Where the session has no task list of its own, the discipline must be self-enforced**",
    "the temptation to skim or compress is materially higher",
    "The 35-paragraph batch cap applies identically in every session.",
    "The mandatory reading order applies identically in every session.",
    "Each step doc's Internal compliance check at the bottom is mandatory in every session.",
    "Auto-invoked validators inside `apply_translations_textmatch.py` and `repack_docx.py` are not negotiable in any "
    "session.",
    "pass that path to every script",
    "The failure mode is the same everywhere (drift, skim, paraphrase from memory)",
    "\"I can hold this in context\"), STOP.",
]


def sentences(s):
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z*`])", flat(s)) if x.strip()]


for tree in TREES:
    print(f"\nC - {tree}: the discipline is whole")
    old = git("show", f"{OLD}:{tree}/SKILL.md").decode("utf-8")
    a = old.index("7. **Chat-mode discipline.**")
    block = [old[a:old.index("## Why text matching matters")]]
    b = old.index("9. **Chat-mode does not relax discipline.**")
    block.append(old[b:old.index("If the user explicitly overrides any of these", b)])
    new = flat(text(f"{tree}/SKILL.md"))
    kept = [s for part in block for s in sentences(part) if not NAMES_A_MODE.search(s)]
    gone = [s for s in kept if s not in new]
    ok(f"{tree}: {len(kept) - len(gone)} of {len(kept)} old sentences that name no mode stand word for word",
       len(kept) >= 8 and not gone, " / ".join(s[:70] for s in gone))
    for s in SAME_ASK:
        ok(f"{tree}: asked of every session - {s[:62]}", flat(s) in new)
    pre = "**The same discipline applies in every session, with a task list or without one — do not skim this step doc, " \
          "do not bundle batches, do not skip the per-step Internal compliance check at the bottom.**"
    docs = [p for p in tracked(tree) if p.startswith(f"{tree}/skill-docs/")]
    n = sum(pre in text(p).splitlines()[0] for p in docs)
    ok(f"{tree}: {n} of {len(docs)} step documents open with it", n == len(docs) == 8)

# ---- D, the commands, run ------------------------------------------------------------------------------------------
print("\nD - the step's own commands, run as the document gives them")
bash = find_bash()
ok("a bash to run them with", bool(bash))
for tree in TREES if bash else ():
    doc = text(f"{tree}/{STEP}")
    sec = doc[doc.index("#### Step 1a"):doc.index("#### Step 1b")]
    blocks = re.findall(r"```bash\n(.*?)```", sec, re.S)
    ok(f"{tree}: two command blocks, the write and the read-back apart", len(blocks) == 2, f"{len(blocks)} found")
    if len(blocks) != 2:
        continue
    py = Path(sys.executable).as_posix()

    def call(block, wd):
        cmd = block.replace("<workdir>", f'"{wd.as_posix()}"').replace("<a word you choose now>", "lantern") \
            .replace("<skill-path>", f'"{(BASE / tree).as_posix()}"')
        cmd = re.sub(r"^python ", lambda m: f'"{py}" ', cmd, flags=re.M)
        ok(f"{tree}: no placeholder left in the command", "<" not in cmd.replace("<<", ""))
        r = subprocess.run([bash, "-c", cmd], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=ENV, cwd=TMP, timeout=120)
        return r.returncode, r.stdout, r.stderr

    wd = TMP / f"{tree}-keeps"
    rc, out, err = call(blocks[0], wd)
    out += err
    ok(f"{tree}: the first block runs, the install is verified and the script prints its usage",
       rc == 0 and "install verified" in out and "usage" in out.lower(), f"rc {rc}")
    rc, out, err = call(blocks[1], wd)
    ok(f"{tree}: a folder that persists: the word comes back", rc == 0 and out.strip() == "lantern", f"rc {rc}")
    ok(f"{tree}: and nothing is left behind in it", list(wd.iterdir()) == [])
    wd = TMP / f"{tree}-forgets"
    call(blocks[0], wd)
    shutil.rmtree(wd)
    rc, out, err = call(blocks[1], wd)
    ok(f"{tree}: a folder that is gone: the second block FAILS and no word comes back",
       rc != 0 and "lantern" not in out, f"rc {rc}")

# ---- E, the audit --------------------------------------------------------------------------------------------------
print("\nE - the diligence audit")


def workdir(tree):
    """A workdir on which every other row of the audit passes; every word of it invented."""
    d = TMP / f"{tree}-audit"
    (d / "final").mkdir(parents=True)
    with zipfile.ZipFile(ROOT / "tests" / "fixtures" / "anchors-and-tabs.docx") as z:
        z.extractall(d / "final")
    shutil.copyfile(ROOT / "tests" / "fixtures" / "anchors-and-tabs.docx", d / "final.docx")
    (d / "paragraphs.json").write_text(json.dumps(
        [{"idx": i, "text": f"Bron {i}.", "en": f"Source {i}.", "runs": [], "style": None} for i in range(4)]),
        encoding="utf-8")
    (d / "source_language.json").write_text('{"source_language": "dutch"}', encoding="utf-8")
    (d / ".validate-state.json").write_text(json.dumps(
        {"validated_indices": [0, 1, 2, 3], "history": [{"timestamp": "2020-01-01T00:00:00Z", "count": 4,
                                                         "indices": [0, 1, 2, 3]}]}), encoding="utf-8")
    return d


for tree in TREES:
    d = workdir(tree)

    def audit(*extra):
        r = subprocess.run([sys.executable, str(BASE / tree / "scripts" / "verify_diligence.py"), str(d), "--docx",
                            str(d / "final.docx"), *extra], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=ENV, timeout=180)
        row = re.search(r"\[(PASS|WARN|FAIL|N/A) *\] Step 1a", r.stdout)
        over = re.search(r"OVERALL: (\w+)", r.stdout)
        return r.returncode, row and row.group(1), over and over.group(1), r.stdout + r.stderr

    rc, row, over, out = audit("--mode", "workspace")
    ok(f"{tree}: --mode workspace: Step 1a PASS, OVERALL PASS, exit 0", (rc, row, over) == (0, "PASS", "PASS"),
       f"{rc} {row} {over}")
    rc, row, over, out = audit("--mode", "chat")
    ok(f"{tree}: --mode chat: Step 1a FAIL, OVERALL FAIL, exit 2", (rc, row, over) == (2, "FAIL", "FAIL"),
       f"{rc} {row} {over}")
    ok(f"{tree}: and it says not to deliver", "do not deliver" in flat(out).lower())
    rc, row, over, out = audit()
    ok(f"{tree}: nothing declared: Step 1a WARN, exit 1 - never silent", (rc, row, over) == (1, "WARN", "WARN"),
       f"{rc} {row} {over}")
    for old_value in ("cowork", "unknown"):
        rc, row, over, out = audit("--mode", old_value)
        ok(f"{tree}: the retired --mode {old_value} is refused", rc == 2 and "invalid choice" in out, f"rc {rc}")

shutil.rmtree(TMP, ignore_errors=True)
print(f"\nSTART CHECK: {CHECKED} check(s), {len(FAIL)} failure(s)")
sys.exit(1 if FAIL else 0)
