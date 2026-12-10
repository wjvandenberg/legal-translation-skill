# -*- coding: utf-8 -*-
"""TESTS FOR THE LOCAL LAWVE-FLAGS CHECK, tools/lawve_flags.py (PLAN-2-step-b.md, section 3.22, sub-step 22.1).

Two halves. THE REAL TREES: the check run on this repository's index against tests/baselines/lawve-known.json must
be green - so a NEW hit of the site's three classes in a skill tree fails this suite, which is in the fast check's
always-list - and its denominator must equal an independent listing of the index. Run with no baseline it must be
red by exactly as many entries as the known file holds FLAG entries, which stays true as step 22 deletes them.

A SCRATCH REPOSITORY: every rule is proved able to FAIL on a planted needle in a throwaway git repository built in a
temporary folder - a new hit, a stale entry, a mislabelled entry, a watch-only hit (warns, never fails), an
unreadable file and an empty tree (both VOID), a commit read with --ref, and a dead matcher (VOID). No skill tree is
written or read by that half.

    uv run python tests/test_lawve_flags.py
"""
import json
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "lawve_flags.py"
KNOWN = ROOT / "tests" / "baselines" / "lawve-known.json"
sys.path.insert(0, str(ROOT / "tools"))
import lawve_flags as lf  # noqa: E402

CHECKED, FAILED = 0, []
ZW = chr(0x200B)


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print("  %s  %s" % ("PASS" if cond else "FAIL", label))
    if not cond:
        FAILED.append(label)
        if detail:
            print("          " + detail.replace("\n", "\n          ")[:1500])


def run(*args, root=ROOT):
    r = subprocess.run([sys.executable, str(TOOL), "--root", str(root), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def git(root, *args):
    return subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=root, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=True).stdout


print("=" * 96)
print("THE LOCAL LAWVE-FLAGS CHECK - the real trees, then a scratch repository")
print("=" * 96)

# ---- the real trees --------------------------------------------------------------------------------------------
print("\n-- the real trees, from the index")
rc, out = run()
ok("the check is GREEN on the index against the known entries", rc == 0, out[-1500:])
ok("its planted control fired", "CONTROL: 13 of 13 needles fired" in out, out[:400])
for tree in lf.TREES:
    n = len([p for p in git(ROOT, "ls-files", "-z", "--", tree + "/").split("\0") if p])
    ok("%s: the denominator equals an independent listing of the index (%d)" % (tree, n),
       n > 0 and ("%s: %d of %d tracked files read" % (tree, n, n)) in out, out[:600])
known = json.loads(KNOWN.read_text(encoding="utf-8"))["entries"]
n_flag = sum(1 for e in known if e["kind"] == "flag")
rc, out = run("--no-baseline")
fails = [ln for ln in out.splitlines() if ln.startswith("  FAIL  NEW ")]
ok("with no baseline it fails exactly once per known FLAG entry (%d)" % n_flag,
   len(fails) == n_flag and rc == (1 if n_flag else 0), "rc %d, %d FAIL lines" % (rc, len(fails)))
ok("every known entry carries a kind the rules give it",
   all(e["kind"] in ("flag", "watch") and e["class"] in "ABC" and e["count"] > 0 for e in known))

# ---- a scratch repository ----------------------------------------------------------------------------------------
print("\n-- a scratch repository")


def onexc(func, path, _):
    Path(path).chmod(stat.S_IWRITE)
    func(path)


tmp = Path(tempfile.mkdtemp(prefix="lawve_flags_"))
try:
    git(tmp, "init", "-q")
    git(tmp, "config", "core.autocrlf", "false")
    BASE = tmp / "known.json"

    def put(rel, text=None, raw=None):
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw if raw is not None else text.encode("utf-8"))
        git(tmp, "add", "--", rel)

    row_text = "under which a franchise operates in the planted row"
    for tree in lf.TREES:
        put(tree + "/lex.md", "| format | Complete system, method and brand %s |\n| dobry stan wod | good status |\n"
                              "| meer dan de helft | more than half |\n" % row_text)
        put(tree + "/guide.md", "the seam: \"a" + ZW + "b\"\nCONCEPT/BOZZA/ENTWURF/PROJET/BORRADOR/MINUTA/TERVEZET/"
                                "PROJEKT/LUONNOS\n")
        put(tree + "/s.py", "x = 1\n")

    rc, out = run("--no-baseline", root=tmp)
    ok("no baseline: RED", rc == 1, out)
    for needle in ("A [complete system] lex.md:1 ", "B [stan] lex.md:2 ", "C [U+200B ZWSP] guide.md:1 "):
        ok("no baseline: a FAIL NEW names %s in both trees" % needle.strip(),
           all(("FAIL  NEW   %s %s" % (t, needle)) in out for t in lf.TREES), out)
    ok("no baseline: the watch hits only WARN (dan, the word list)",
       "WARN  NEW   uk B [dan]" in out and "WARN  NEW   uk C [slash-joined word list]" in out
       and "FAIL  NEW   uk B [dan]" not in out, out)
    ok("it prints file:line and a label, never the line's text", row_text not in out, out)
    ok("the scratch denominator is 3 of 3 a tree",
       "uk: 3 of 3 tracked files read" in out and "us: 3 of 3 tracked files read" in out, out)

    rc, out = run("--baseline", str(BASE), "--write-baseline", root=tmp)
    ok("--write-baseline writes the known file", rc == 0 and BASE.is_file(), out)
    ok("the known file is LF, no BOM", BASE.read_bytes()[:1] == b"{" and bytes([13]) not in BASE.read_bytes())
    rc, out = run("--baseline", str(BASE), root=tmp)
    ok("with its baseline: GREEN", rc == 0 and "VERDICT: GREEN" in out, out)

    put("us/guide.md", "the seam: \"a" + ZW + "b\" and \"c" + ZW + "d\"\nCONCEPT/BOZZA/ENTWURF/PROJET/BORRADOR/"
                       "MINUTA/TERVEZET/PROJEKT/LUONNOS\n")
    rc, out = run("--baseline", str(BASE), root=tmp)
    ok("one more ZWSP in a known file: RED, 2 found 1 known",
       rc == 1 and "FAIL  NEW   us C [U+200B ZWSP] guide.md:1,1  (2 found, 1 known)" in out, out)

    put("us/guide.md", "the seam, shown as U+200B\nCONCEPT/BOZZA/ENTWURF/PROJET/BORRADOR/MINUTA/TERVEZET/PROJEKT/"
                       "LUONNOS\n")
    rc, out = run("--baseline", str(BASE), root=tmp)
    ok("a known FLAG hit removed: RED, a STALE entry to delete",
       rc == 1 and "FAIL  STALE us C [U+200B ZWSP] guide.md  (0 found, 1 known)" in out, out)
    put("us/guide.md", "the seam: \"a" + ZW + "b\"\nCONCEPT/BOZZA/ENTWURF/PROJET/BORRADOR/MINUTA/TERVEZET/PROJEKT/"
                       "LUONNOS\n")

    put("uk/new.md", "a new row: unrestricted access granted\n")
    rc, out = run("--baseline", str(BASE), root=tmp)
    ok("a new file with a new FLAG hit: RED", rc == 1 and "FAIL  NEW   uk A [unrestricted access] new.md:1" in out,
       out)
    put("uk/new.md", "a new row: the charterer assumes full control; aim and dan\n")
    rc, out = run("--baseline", str(BASE), root=tmp)
    ok("a new file with WATCH hits only: GREEN, three warnings",
       rc == 0 and out.count("WARN  NEW   uk ") == 3 and "VERDICT: GREEN" in out, out)
    git(tmp, "rm", "-q", "--cached", "uk/new.md")

    doc = json.loads(BASE.read_text(encoding="utf-8"))
    for e in doc["entries"]:
        if e["label"] == "stan" and e["tree"] == "uk":
            e["kind"] = "watch"
    bad = tmp / "bad.json"
    bad.write_bytes(json.dumps(doc).encode("utf-8"))
    rc, out = run("--baseline", str(bad), root=tmp)
    ok("a known file that relabels a FLAG as a watch: RED (MISLABELLED)", rc == 1 and "MISLABELLED uk B stan" in out,
       out)

    rc, out = run("--baseline", str(tmp / "absent.json"), root=tmp)
    ok("an unreadable known file: VOID", rc == 2 and "VERDICT: VOID" in out, out)

    doc = json.loads(BASE.read_text(encoding="utf-8"))
    doc["entries"].append(dict(doc["entries"][0]))
    dup = tmp / "dup.json"
    dup.write_bytes(json.dumps(doc).encode("utf-8"))
    rc, out = run("--baseline", str(dup), root=tmp)
    ok("a known file with one key twice: VOID", rc == 2 and "VERDICT: VOID" in out, out)

    rc, out = run("--baseline", str(BASE), "--ref", "no-such-ref", root=tmp)
    ok("a ref git cannot resolve: VOID (2), not a crash read as RED (1)",
       rc == 2 and "READ: git could not list or read the trees" in out and "Traceback" not in out, out)

    put("uk/bin.md", raw=bytes([0xFF, 0xFE, 0x41, 0x42]))
    rc, out = run("--baseline", str(BASE), root=tmp)
    ok("a tracked file that is not UTF-8: VOID, named UNREAD, 3 of 4",
       rc == 2 and "UNREAD uk/bin.md" in out and "uk: 3 of 4 tracked files read" in out, out)
    git(tmp, "rm", "-q", "--cached", "uk/bin.md")

    git(tmp, "-c", "user.name=lawve-test", "-c", "user.email=lawve-test", "commit", "-q", "-m", "scratch")
    sha = git(tmp, "rev-parse", "HEAD").strip()
    put("uk/lex.md", "| clean | row |\n")
    rc, out = run("--baseline", str(BASE), "--ref", sha, root=tmp)
    ok("--ref reads the commit, not the index: GREEN on the committed tree",
       rc == 0 and ("from commit " + sha) in out, out)
    rc, out = run("--baseline", str(BASE), root=tmp)
    ok("... and the index, which has lost the uk row's hits: RED, STALE",
       rc == 1 and "FAIL  STALE uk A [complete system] lex.md" in out, out)

    for p in ("us/lex.md", "us/guide.md", "us/s.py"):
        git(tmp, "rm", "-q", "--cached", p)
    rc, out = run("--baseline", str(BASE), root=tmp)
    ok("a tree listing no tracked file: VOID", rc == 2 and "EMPTY  us/" in out, out)
finally:
    shutil.rmtree(tmp, onexc=onexc)
ok("the scratch repository is removed", not tmp.exists())

# ---- a dead matcher --------------------------------------------------------------------------------------------
print("\n-- a dead matcher")
import re  # noqa: E402

saved = lf.ACCESS
lf.ACCESS = re.compile(r"(?!x)x")
try:
    import contextlib
    import io

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = lf.main(["--no-baseline"])
    out = buf.getvalue()
finally:
    lf.ACCESS = saved
ok("a matcher that cannot fire: VOID before anything is read",
   rc == 2 and "CONTROL: DEAD" in out and "tracked files read" not in out, out)
ok("the restored matcher passes its control again", lf.run_control() is None)

# ---- the fast character class against the rule it replaced -------------------------------------------------------
print("\n-- the invisible-character class, every code point")
diff = [cp for cp in range(0x110000) if 0xD800 > cp or cp > 0xDFFF
        if bool(lf.INVISIBLE.fullmatch(chr(cp))) != lf.invisible(cp)]
ok("INVISIBLE matches exactly the code points invisible() names, all 1,112,064 (none differ)", not diff,
   " ".join("U+%04X" % cp for cp in diff[:20]))

print("\nLAWVE FLAGS: %d check(s), %d failure(s)" % (CHECKED, len(FAILED)))
sys.exit(1 if FAILED else 0)
