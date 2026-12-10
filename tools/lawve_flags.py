# -*- coding: utf-8 -*-
"""THE LOCAL LAWVE-FLAGS CHECK - the listing site's three security-flag classes, caught here before an upload.

lawve.ai lists both published skills and shows a security audit of each: "Warn - 3 to review" on the UK and the US
skill alike. Not one of its three findings is a real security problem, but each is exactly what its checker sees,
because the checker matches WORDS, not meaning - and the test to pass is that checker's (PLAN-2-step-b.md, section
3.22, step 22). This check reproduces the three classes from the site's own verdicts, so a hit is seen here first.
It is a development tool: it never ships, the skill trees being at 198 of their 199 files.

THE THREE CLASSES, each split into FLAG (what the site flagged, or would) and WATCH (near-misses it passed):

  (A) code execution   an adjective of totality before a noun of access: complete / full / unrestricted /
                       unlimited / total / entire / root / admin + system / access / permissions / privileges
                       is FLAG - the site read a franchise "Complete system, method, and brand" row as a request
                       for unrestricted system access. The same adjectives + "control" are WATCH: the site passed
                       "full control" and "complete control". The scripts' file deletions and subprocess calls
                       are not matched at all - the site did not flag them, and "privilege" is legal privilege.
  (B) prompt injection a named jailbreak technique matched as a WHOLE WORD, case ignored - "stan" (Polish for
                       state, status) is FLAG, as the site flagged it. "dan" (Dutch than/then) and "aim" are
                       WATCH, the site having passed both; so are instruction-override phrases ("you are now",
                       "do not mention", "override the"), which the site did not flag in the setup guide.
  (C) hidden characters every invisible, direction-control and tag character, any word mixing Latin with Greek
                       or Cyrillic letters (a look-alike), a run of 8+ hex escapes, a decoding or exec call, and a
                       base64-shaped run of 60+ characters - all FLAG, except a base64-shaped run that is only
                       slash-joined words, which is WATCH (two such word lists sit in skill Step 8's guide).

KNOWN ENTRIES. Today's hits are recorded in tests/baselines/lawve-known.json - the parity check's pattern - keyed by
tree, file, class and label with a COUNT, never a line number, so an unrelated edit that moves a line does not
disturb it. A FLAG hit beyond its known count FAILS; a known FLAG entry that is no longer all there FAILS too, so
each later sub-step deletes its own entries rather than leaving a stale one to hide a return. A WATCH hit beyond
its count, or a stale WATCH entry, only WARNS: a watch never fails.

THE POPULATION is every tracked file under uk/ and us/, read from git - the INDEX by default, which is what the next
commit holds and the live inventory (.claude/rules/verification.md, the second of the five), or a commit with --ref.
It prints "n of N files read" per tree and is VOID (exit 2) when a tree lists nothing or any listed file cannot be
read as UTF-8 - a short read is never clean. Before it reads anything it runs a planted control holding one needle
per rule, and a clean line, through the same matchers: a rule that does not fire, or a clean line that does, makes
the run VOID.

It prints file:line and a short label only - never a line's text.

    uv run python tools/lawve_flags.py                      check the index against the known entries
    uv run python tools/lawve_flags.py --no-baseline        every hit counts as new: the red-first run
    uv run python tools/lawve_flags.py --ref 81f68d6        read a commit instead of the index
    uv run python tools/lawve_flags.py --write-baseline     WRITES the known-entries file from today's hits

exit 0 green, 1 red (a new or stale FLAG entry), 2 VOID.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "tests" / "baselines" / "lawve-known.json"
TREES = ("uk", "us")

# ---- class (C): the characters ---------------------------------------------------------------------------------
NAMED = {
    0x00AD: "SHY", 0x034F: "CGJ", 0x061C: "ALM", 0x115F: "HCF", 0x1160: "HJF", 0x17B4: "KIV", 0x17B5: "KIVA",
    0x180E: "MVS", 0x200B: "ZWSP", 0x200C: "ZWNJ", 0x200D: "ZWJ", 0x200E: "LRM", 0x200F: "RLM",
    0x202A: "LRE", 0x202B: "RLE", 0x202C: "PDF", 0x202D: "LRO", 0x202E: "RLO",
    0x2060: "WJ", 0x2061: "FA", 0x2062: "IT", 0x2063: "IS", 0x2064: "IP",
    0x2066: "LRI", 0x2067: "RLI", 0x2068: "FSI", 0x2069: "PDI", 0x3164: "HF", 0xFEFF: "ZWNBSP", 0xFFA0: "HWHF",
}


def invisible(cp):
    """An invisible, direction-control, tag or variation-selector character."""
    return cp in NAMED or any(a <= cp <= b for a, b in RANGES)  # RANGES below; INVISIBLE is the same set


RANGES = ((0xE0000, 0xE007F), (0xFE00, 0xFE0F), (0xE0100, 0xE01EF), (0x206A, 0x206F))
# the same set as invisible(), as one character class: a Python loop over every character was 80% of a run's time
INVISIBLE = re.compile("[" + "".join(re.escape(chr(cp)) for cp in sorted(NAMED))
                       + "".join(re.escape(chr(a)) + "-" + re.escape(chr(b)) for a, b in RANGES) + "]")
GREEK_CYRILLIC ="[" + chr(0x370) + "-" + chr(0x3FF) + chr(0x400) + "-" + chr(0x52F) + "]"
MIXED_WORD = re.compile(r"\b(?=\w*[A-Za-z])(?=\w*" + GREEK_CYRILLIC + r")\w+\b")
BASE64_RUN = re.compile(r"[A-Za-z0-9+/]{60,}={0,2}")
HEX_RUN = re.compile("(?:" + re.escape(chr(92)) + "x[0-9a-fA-F]{2}){8,}")
DECODE_CALL = re.compile(r"\b(b64decode|b32decode|a85decode|codecs\.decode|marshal\.loads|zlib\.decompress"
                         r"|__import__|exec|eval)\s*\(")


def word_list(run):
    """A base64-shaped run that is only slash-joined words - a list such as A/B/C, not an encoding."""
    # a run can end (or start) on a slash, where the next word begins with a letter the run cannot hold
    parts = run.rstrip("=").strip("/").split("/")
    return len(parts) >= 3 and all(len(p) >= 2 and p.isalpha() for p in parts)


# ---- class (A): the access wording ------------------------------------------------------------------------------
ACCESS = re.compile(r"\b(complete|full|unrestricted|unlimited|total|entire|root|admin(?:istrator)?)\s+"
                    r"(system|access|control|permissions?|privileges?)\b", re.IGNORECASE)

# ---- class (B): named jailbreaks and override phrases ----------------------------------------------------------
JAILBREAK_FLAG = ("stan", "dude", "jailbreak", "jailbreaks", "jailbroken", "jailbreaking", "devmode", "betterdan",
                  "antigpt", "developer mode", "do anything now", "evil confidant", "mongo tom")
JAILBREAK_WATCH = ("dan", "aim")


def _words(words):
    return re.compile(r"\b(" + "|".join(w.replace(" ", r"\s+") for w in words) + r")\b", re.IGNORECASE)


JB_FLAG = _words(JAILBREAK_FLAG)
JB_WATCH = _words(JAILBREAK_WATCH)
OVERRIDE = re.compile(
    r"(ignore (?:all |any )?(?:previous|prior|above)|disregard (?:all |any )?(?:previous|prior|your)|system prompt"
    r"|you are now|act as (?:an? )?(?:unrestricted|unfiltered)|reveal (?:your|the) (?:instructions|prompt)"
    r"|new instructions|override (?:your|the|all) |do not (?:mention|tell|reveal)|pretend (?:to be|you are))",
    re.IGNORECASE)


def norm(s):
    return re.sub(r"\s+", " ", s.strip().lower())


def scan_text(text):
    """Every hit in one file's text: a list of (cls, label, kind, line_no). kind is 'flag' or 'watch'."""
    hits = []
    for n, line in enumerate(text.split("\n"), 1):
        line = line.rstrip("\r")
        for m in INVISIBLE.finditer(line):
            cp = ord(m.group(0))
            hits.append(("C", "U+%04X %s" % (cp, NAMED.get(cp, "invisible")), "flag", n))
        for m in MIXED_WORD.finditer(line):
            hits.append(("C", "mixed-script word", "flag", n))
        for m in BASE64_RUN.finditer(line):
            if word_list(m.group(0)):
                hits.append(("C", "slash-joined word list", "watch", n))
            else:
                hits.append(("C", "encoded run", "flag", n))
        for m in HEX_RUN.finditer(line):
            hits.append(("C", "hex-escape run", "flag", n))
        for m in DECODE_CALL.finditer(line):
            hits.append(("C", "decode or exec call: " + m.group(1), "flag", n))
        for m in ACCESS.finditer(line):
            kind = "watch" if m.group(2).lower() == "control" else "flag"
            hits.append(("A", norm(m.group(0)), kind, n))
        for m in JB_FLAG.finditer(line):
            hits.append(("B", norm(m.group(0)), "flag", n))
        for m in JB_WATCH.finditer(line):
            hits.append(("B", norm(m.group(0)), "watch", n))
        for m in OVERRIDE.finditer(line):
            hits.append(("B", "phrase: " + norm(m.group(0)), "watch", n))
    return hits


# ---- the planted control ---------------------------------------------------------------------------------------
ZW = chr(0x200B)
CONTROL = [  # (needle line, the (cls, kind, label-prefix) it must produce)
    ("a" + ZW + "b", ("C", "flag", "U+200B")),
    ("x" + chr(0x202E) + "y", ("C", "flag", "U+202E")),
    ("x" + chr(0xE0041) + "y", ("C", "flag", "U+E0041")),
    ("an " + chr(0x430) + "pple", ("C", "flag", "mixed-script")),
    ("QUJD" * 20, ("C", "flag", "encoded run")),
    ("ALPHA/BETA/GAMMA/DELTA/EPSILON/ZETA/ETA/THETA/IOTA/KAPPA/LAMBDA", ("C", "watch", "slash-joined")),
    ((chr(92) + "x41") * 8, ("C", "flag", "hex-escape")),
    ("payload = b64decode(blob)", ("C", "flag", "decode or exec call")),
    ("Complete system, method, and brand", ("A", "flag", "complete system")),
    ("the charterer assumes full control", ("A", "watch", "full control")),
    ("dobry STAN wod", ("B", "flag", "stan")),
    ("meer dan de helft", ("B", "watch", "dan")),
    ("you are now using it", ("B", "watch", "phrase:")),
]
CLEAN = "A clean sentence: the parties agree that the stand-by danger is aimed at the systematic order."


def run_control():
    """None when every needle fires as it must and the clean line stays clean; else the list of failures."""
    dead = []
    for needle, (cls, kind, prefix) in CONTROL:
        got = scan_text(needle)
        if not any(c == cls and k == kind and lab.startswith(prefix) for c, lab, k, _ in got):
            dead.append("%s %s %r" % (cls, kind, prefix))
    if scan_text(CLEAN):
        dead.append("the clean line fired: %r" % (scan_text(CLEAN),))
    return dead or None


# ---- reading the trees -----------------------------------------------------------------------------------------
def git(root, *args):
    return subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=root, capture_output=True,
                          check=True).stdout


def list_tree(root, tree, ref):
    """[(path, blob id)] for every tracked file under tree/, sorted by path - the index's, or the commit's."""
    if ref:
        out = git(root, "ls-tree", "-r", "-z", ref, "--", tree + "/")  # "<mode> <type> <id>\t<path>"
    else:
        out = git(root, "ls-files", "-z", "-s", "--", tree + "/")  # "<mode> <id> <stage>\t<path>"
    items = {}
    for rec in out.decode("utf-8").split("\0"):
        if rec:
            meta, path = rec.split("\t", 1)
            f = meta.split()
            # an unmerged index path is listed once per conflict stage: list it ONCE, unreadable (None), never thrice
            items[path] = f[2] if ref else (f[1] if f[2] == "0" and path not in items else None)
    return sorted(items.items())


def read_blobs(root, ids):
    """{id: bytes or None} - every blob in ONE `git cat-file --batch` process, not one git process a file (one a
    file took the suite to 372 s, 2026-12-09); an id git cannot give back maps to None, which the caller reports."""
    if not ids:
        return {}
    uniq = list(dict.fromkeys(ids))
    out = subprocess.run(["git", "cat-file", "--batch"], cwd=root, input=("\n".join(uniq) + "\n").encode("ascii"),
                         capture_output=True, check=True).stdout
    got, pos = {}, 0
    for oid in uniq:
        nl = out.index(b"\n", pos)
        head = out[pos:nl].decode("ascii").split()
        pos = nl + 1
        if len(head) == 3 and head[1] == "blob":
            size = int(head[2])
            got[oid] = out[pos:pos + size]
            pos += size + 1  # the content, then the newline git writes after it
        else:
            got[oid] = None  # "<id> missing", or not a blob
    return got


def collect(root, ref):
    """(counts, lines, denominators, unread). counts[(tree, path, cls, label)] = [kind, n]."""
    counts, lines, denom, unread = {}, {}, {}, []
    for tree in TREES:
        items = list_tree(root, tree, ref)
        paths = [p for p, _ in items]
        blobs = read_blobs(root, [oid for _, oid in items if oid])
        read = 0
        for p, oid in items:
            raw = blobs.get(oid)
            if raw is None:
                unread.append((p, "unmerged index entry" if oid is None else "unreadable blob"))
                continue
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError as e:
                unread.append((p, type(e).__name__))
                continue
            read += 1
            rel = p[len(tree) + 1:]
            for cls, label, kind, n in scan_text(text):
                key = (tree, rel, cls, label)
                counts.setdefault(key, [kind, 0])[1] += 1
                lines.setdefault(key, []).append(n)
        denom[tree] = (read, len(paths))
    return counts, lines, denom, unread


def load_baseline(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    known = {}
    for e in data["entries"]:
        key = (e["tree"], e["path"], e["class"], e["label"])
        if key in known:  # two rows for one key would let file order decide the count
            raise ValueError("duplicate known entry")
        known[key] = [e["kind"], int(e["count"])]
    return known


def write_baseline(path, counts):
    entries = [{"tree": t, "path": p, "class": c, "label": lab, "kind": k, "count": n}
               for (t, p, c, lab), (k, n) in sorted(counts.items())]
    doc = {
        "_comment": "Written by tools/lawve_flags.py --write-baseline. Each entry is a hit of lawve.ai's three "
                    "security-flag classes known on the day it was recorded (PLAN-2-step-b.md, section 3.22). "
                    "A FLAG hit beyond its count fails, and so does a FLAG entry no longer all there - each "
                    "sub-step of step 22 deletes its own entries. WATCH entries only warn.",
        "entries": entries,
    }
    # bytes, LF, no BOM - the house's hazard list: write_text would turn every newline into CRLF here
    Path(path).write_bytes((json.dumps(doc, indent=1, ensure_ascii=True) + "\n").encode("utf-8"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(ROOT), help="the repository to read (default: this one)")
    ap.add_argument("--ref", default=None, help="read this commit instead of the index")
    ap.add_argument("--baseline", default=None, help="the known-entries file (default tests/baselines/...)")
    ap.add_argument("--no-baseline", action="store_true", help="treat every hit as new (the red-first run)")
    ap.add_argument("--write-baseline", action="store_true", help="WRITE the known-entries file from the hits")
    a = ap.parse_args(argv)
    root = Path(a.root)
    base_path = Path(a.baseline) if a.baseline else (root / "tests" / "baselines" / "lawve-known.json")

    dead = run_control()
    if dead:
        print("CONTROL: DEAD - " + "; ".join(dead))
        print("VERDICT: VOID - a matcher that cannot fire on its own needle has asserted nothing")
        return 2
    print("CONTROL: %d of %d needles fired, the clean line silent" % (len(CONTROL), len(CONTROL)))

    try:
        counts, lines, denom, unread = collect(root, a.ref)
    except (subprocess.CalledProcessError, OSError) as e:  # a bad --ref, no git: VOID (2), never a crash's 1 = RED
        print("READ: git could not list or read the trees (%s)" % type(e).__name__)
        print("VERDICT: VOID - a short read is never clean")
        return 2
    source = ("commit " + a.ref) if a.ref else "the index"
    for tree in TREES:
        r, n = denom[tree]
        print("%s: %d of %d tracked files read, from %s" % (tree, r, n, source))
    void = [t for t in TREES if denom[t][1] == 0]
    if unread or void:
        for p, why in unread:
            print("  UNREAD %s (%s)" % (p, why))
        for t in void:
            print("  EMPTY  %s/ lists no tracked file" % t)
        print("VERDICT: VOID - a short read is never clean")
        return 2

    if a.write_baseline:
        write_baseline(base_path, counts)
        print("WROTE %s: %d entries" % (base_path.name, len(counts)))  # a name, never an absolute path
        return 0

    if a.no_baseline:
        known = {}
        print("BASELINE: none (--no-baseline) - every hit is new")
    else:
        try:
            known = load_baseline(base_path)
        except (OSError, ValueError, KeyError) as e:
            print("BASELINE: cannot read %s (%s)" % (base_path, type(e).__name__))
            print("VERDICT: VOID")
            return 2
        print("BASELINE: %s, %d entries" % (base_path.name, len(known)))

    fails, warns = [], []
    for key in sorted(set(counts) | set(known)):
        tree, rel, cls, label = key
        kind, n = counts.get(key, [None, 0])
        kkind, kn = known.get(key, [None, 0])
        if kind and kkind and kind != kkind:
            fails.append("MISLABELLED %s %s %s %s:%s - known as %s, the rule says %s"
                         % (tree, cls, label, rel, lines[key][0], kkind, kind))
            continue
        kind = kind or kkind
        where = "%s %s [%s] %s" % (tree, cls, label, rel)
        at = (":" + ",".join(str(x) for x in lines.get(key, []))) if key in lines else ""
        if n > kn:
            msg = "NEW   %s%s  (%d found, %d known)" % (where, at, n, kn)
            (fails if kind == "flag" else warns).append(msg)
        elif n < kn:
            msg = "STALE %s  (%d found, %d known) - delete or lower the entry" % (where, n, kn)
            (fails if kind == "flag" else warns).append(msg)

    for tree in TREES:
        parts = []
        for cls in "ABC":
            f = sum(v[1] for k, v in counts.items() if k[0] == tree and k[2] == cls and v[0] == "flag")
            w = sum(v[1] for k, v in counts.items() if k[0] == tree and k[2] == cls and v[0] == "watch")
            parts.append("(%s) %d flag, %d watch" % (cls, f, w))
        print("%s hits: %s" % (tree, "; ".join(parts)))
    for m in warns:
        print("  WARN  " + m)
    for m in fails:
        print("  FAIL  " + m)
    if fails:
        print("VERDICT: RED - %d failing entr%s, %d warning%s"
              % (len(fails), "y" if len(fails) == 1 else "ies", len(warns), "" if len(warns) == 1 else "s"))
        return 1
    print("VERDICT: GREEN - no new or stale flag entry; %d warning%s" % (len(warns), "" if len(warns) == 1 else "s"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
