# -*- coding: utf-8 -*-
"""TESTS FOR THE TWO RELEASE TOOLS, tools/package.py and tools/publish.py (PLAN-4-publish.md, step 2).

ON SCRATCH REPOSITORIES ONLY: a small invented source repository with a uk/ and a us/ tree and their manifests, a
small invented "install repository" and a bare one standing in for its server, all in a temporary folder. No real
install repository is named, read or reached. One arm then packages THIS repository's own trees into that folder, when
they are committed clean, and lets the packaged skill run its own install check.

  P  package.py: the list and the bytes are the manifest's; the same commit gives the same bytes; README and LICENSE
     stay out; every refusal - a change not committed, an unknown file, no manifest, a stale one, one that lists
     another file, a 200th file - and a refused run writes nothing
  Q  publish.py without --push: the copy is staged, the difference shown, nothing committed, nothing sent; a README of
     the clone untouched; a file gone from the tree removed, another kept; a second run the same; every refusal - the
     wrong variant, a clone with changes of its own, this repository itself, a clone that rewrites line endings
  R  publish.py --push: refused for another repository or version, unreleased, unmerged or not yet copied; and with all
     of it in order, the stand-in server holds the tree's exact bytes; and after an upload that failed, the same
     command sends what is left, once, and nothing else
  S  this repository's own two trees, packaged, pass their own install check; one byte changed, they stop

    uv run --with lxml python tests/test_release_tools.py
"""
import contextlib
import io
import json
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_manifest as bm  # noqa: E402
import package as pk  # noqa: E402
import publish as pb  # noqa: E402

CHECKED, FAILED = 0, []
TMP = Path(tempfile.mkdtemp(prefix="rel-"))


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print("  %s  %s" % ("PASS" if cond else "FAIL", label))
    if not cond:
        FAILED.append(label)
        if detail:
            print("          " + str(detail).strip().replace("\n", "\n          ")[-900:])


def git(root, *args):
    return subprocess.run(["git", "-c", "core.quotePath=false", "-c", "user.name=Test", "-c",
                           "user.email=test", "-c", "core.autocrlf=false", *args], cwd=root,
                          capture_output=True, check=True).stdout


def put(root, files):
    for rel, data in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(data)


def call(main, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main([str(a) for a in args])
    return rc, buf.getvalue()


def onexc(func, path, _):
    Path(path).chmod(stat.S_IWRITE)
    func(path)


# ---- the invented source repository ------------------------------------------------------------------------------
def skill(tree):
    name = "demo-skill" + ("" if tree == "uk" else "-US")
    front = ["---", "metadata:", "  author: nobody", f"name: {name}", "---", "# Demo", ""]
    return {"SKILL.md": "\n".join(front).encode(),
            "scripts/run.py": b"print('a')\n", "sub-lexicons/x.md": b"| a | b |\r\n| c | d |\r\n",
            "references/r.md": "café\n".encode("utf-8")}


def write_manifests(root, version="unreleased"):
    for tree in bm.TREES:
        blobs = {p.relative_to(root / tree).as_posix(): p.read_bytes() for p in (root / tree).rglob("*")
                 if p.is_file() and p.relative_to(root / tree).as_posix() != bm.NAME}
        (root / tree / bm.NAME).write_bytes(bm.build(tree, blobs, version=version))


def commit(root, note="x"):
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", note)


def new_source(name, version="unreleased"):
    root = TMP / name
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    (root / ".gitignore").write_bytes(b"dist/\n")
    for tree in bm.TREES:
        put(root / tree, skill(tree))
    write_manifests(root, version)
    commit(root)
    git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    return root


try:
    print("\nP - package.py")
    S = new_source("src")
    out = TMP / "out"
    rc, said = call(pk.main, "--root", S, "--out", out)
    made = sorted(out.glob("*.zip")) if out.is_dir() else []
    ok("a clean commit: two archives, exit 0", rc == 0 and len(made) == 2, said)
    for tree in bm.TREES:
        path = next(p for p in made if f"-{tree.upper()}-" in p.name)
        with zipfile.ZipFile(path) as z:
            got = {n: z.read(n) for n in z.namelist()}
        top = "demo-skill" + ("" if tree == "uk" else "-US")
        want = {f"{top}/{p}": b for p, b in skill(tree).items()}
        manifest = json.loads(got.get(f"{top}/{bm.NAME}", b"{}") or b"{}")
        ok(f"{tree}: the names are the manifest's and the manifest, under the skill's own name",
           set(got) == set(want) | {f"{top}/{bm.NAME}"} and set(manifest.get("entries", {})) == set(skill(tree)), got)
        ok(f"{tree}: every byte as committed", all(got.get(n) == b for n, b in want.items()))
    first = {p.name: p.read_bytes() for p in made}
    out2 = TMP / "out2"
    call(pk.main, "--root", S, "--out", out2)
    ok("the same commit packaged again gives the same bytes",
       first and first == {p.name: p.read_bytes() for p in out2.glob("*.zip")})
    ok("a test package says so in its name, with eight characters of its tree",
       all(p.name.startswith(f"legal-translation-{v}-unreleased-") and len(p.name) == len(
           f"legal-translation-{v}-unreleased-.zip") + 8 for v, p in zip(("UK", "US"), made)), [p.name for p in made])
    REL = new_source("rel", version="2.0")
    rc, said = call(pk.main, "--root", REL)
    ok("release 2.0: two zips named for sharing, in dist/, which git does not see",
       rc == 0 and sorted(p.name for p in (REL / "dist").iterdir()) == ["legal-translation-UK-2.0.zip",
                                                                       "legal-translation-US-2.0.zip"]
       and git(REL, "status", "--porcelain") == b"", said)
    ok("this repository ignores dist/ too", subprocess.run(["git", "check-ignore", "-q", "dist/x.zip"], cwd=ROOT)
       .returncode == 0)
    ok("the repository is as clean as before", git(S, "status", "--porcelain") == b"")

    def refused(label, root, word, *extra):
        d = TMP / "never"
        rc, said = call(pk.main, "--root", root, "--out", d, *extra)
        ok(f"REFUSED, nothing written: {label}", rc == 1 and "REFUSED" in said and word in said and not d.exists(), said)

    put(S, {"uk/scripts/run.py": b"print('b')\n"})
    refused("a change not committed", S, "not clean")
    git(S, "checkout", "-q", "--", "uk")
    put(S, {"us/scripts/new.py": b"1\n"})
    refused("a file git does not know", S, "not clean")
    (S / "us/scripts/new.py").unlink()
    put(S, {"uk/scripts/run.py": b"print('c')\n"})
    commit(S)
    refused("a committed change the manifest does not know", S, "stale")
    put(S, {"uk/scripts/run.py": b"print('a')\n", "uk/extra.md": b"e\n"})
    commit(S)
    refused("a committed file the manifest does not list", S, "do not list the same files")
    git(S, "rm", "-q", "uk/extra.md", "uk/" + bm.NAME)
    git(S, "commit", "-q", "-m", "no manifest")
    refused("no manifest", S, "is missing")
    T = new_source("full")
    put(T / "uk", {f"references/n{i:03}.md": b"n\n" for i in range(195)})
    write_manifests(T)
    commit(T)
    refused("a 200th file", T, "the limit is 199")
    git(T, "rm", "-q", "uk/references/n000.md")
    write_manifests(T)
    commit(T)
    rc, said = call(pk.main, "--root", T, "--out", TMP / "out3", "--variant", "uk")
    ok("and 199 files are packaged - the limit is the limit", rc == 0 and "199 files" in said, said)
    L = new_source("lic")
    put(L / "uk", {"README.md": b"hello\n", "LICENSE": b"terms\n"})
    commit(L)
    rc, said = call(pk.main, "--root", L, "--out", TMP / "out4", "--variant", "uk")
    names = [n for p in (TMP / "out4").glob("*.zip") for n in zipfile.ZipFile(p).namelist()]
    ok("a README.md and a LICENSE in the tree stay out of the package",
       rc == 0 and len(names) == 5 and not [n for n in names if n.endswith(("README.md", "LICENSE"))], said)
    write_manifests(L)
    commit(L)
    refused("a manifest that lists a README: the installed copy would fail its own check", L, "do not list the same",
            "--variant", "uk")

    print("\nQ - publish.py, the copy that stops")
    S = new_source("src2", version="v0.1-demo")
    SERVER = TMP / "server.git"
    git(TMP, "init", "-q", "--bare", "-b", "main", str(SERVER))

    def new_clone(name, **more):
        c = TMP / name
        git(TMP, "clone", "-q", str(SERVER), str(c))
        git(c, "config", "user.name", "Test")
        git(c, "config", "user.email", "test")
        git(c, "config", "core.autocrlf", "false")
        return c

    seed = new_clone("seed")
    put(seed, {**skill("uk"), "scripts/run.py": b"print('old')\n", "scripts/retired.py": b"old\n",
               "README.md": b"his words\n", "NOTES.txt": b"kept\n"})
    commit(seed, "the last release")
    git(seed, "push", "-q", "origin", "HEAD:main")
    before = git(SERVER, "rev-parse", "main")
    C = new_clone("clone")
    rc, said = call(pb.main, "--root", S, "--variant", "uk", "--clone", C)
    ok("exit 0, and it says nothing was published", rc == 0 and "SHOWN, NOT PUBLISHED" in said, said)
    ok("the difference names the changed file and the one removed", "scripts/run.py" in said and "retired.py" in said, said)
    ok("no commit in the clone, and the server untouched",
       git(C, "rev-parse", "HEAD") == before == git(SERVER, "rev-parse", "main"))
    ok("the clone holds the tree's bytes", all((C / p).read_bytes() == b for p, b in skill("uk").items())
       and (C / bm.NAME).is_file())
    ok("its README is untouched", (C / "README.md").read_bytes() == b"his words\n")
    ok("a skill file gone from the tree is removed; a file of its own is kept, and named",
       not (C / "scripts/retired.py").exists() and (C / "NOTES.txt").is_file() and "NOTES.txt" in said, said)
    rc, again = call(pb.main, "--root", S, "--variant", "uk", "--clone", C)
    ok("a second run shows the same and refuses nothing", rc == 0 and "scripts/run.py" in again, again)

    git(C, "reset", "-q", "--hard")
    put(C, {"README.md": b"his new words\n"})
    git(C, "commit", "-q", "-am", "the README he asked for")
    rc, shown = call(pb.main, "--root", S, "--variant", "uk", "--clone", C)
    ok("a README change committed in the clone by hand is in the difference he reads", rc == 0 and "README.md " in
       shown.split("copied")[0], shown)

    def stops(label, word, *args):
        head, srv = git(C, "rev-parse", "HEAD"), git(SERVER, "rev-parse", "main")
        rc, said = call(pb.main, *args)
        ok(f"REFUSED, nothing committed or sent: {label}", rc == 1 and "REFUSED" in said and word in said
           and git(C, "rev-parse", "HEAD") == head and git(SERVER, "rev-parse", "main") == srv, said)

    stops("the US tree into the UK clone", "wrong variant", "--root", S, "--variant", "us", "--clone", C)
    stops("the source repository itself", "source repository", "--root", S, "--variant", "uk", "--clone", S)
    stops("a folder inside a repository", "not the top", "--root", S, "--variant", "uk", "--clone", C / "scripts")
    D = new_clone("clone2")
    put(D, {"README.md": b"half an edit\n"})
    stops("a clone with a change of its own", "did not make", "--root", S, "--variant", "uk", "--clone", D)
    ok("and that change is still there", (D / "README.md").read_bytes() == b"half an edit\n")
    E = new_clone("clone3")
    git(E, "rm", "-q", "sub-lexicons/x.md")            # git rewrites only a file it does not already hold with CRLF
    put(E, {".gitattributes": b"* text=auto\n"})
    commit(E, "a line-ending rule")
    stops("a clone that rewrites line endings on the way in", "line-ending", "--root", S, "--variant", "uk", "--clone", E)

    print("\nR - publish.py --push")

    said_yes = f"{TMP.name}/server@v0.1-demo"
    ARGS = ("--root", S, "--variant", "uk", "--clone", C, "--push")
    stops("another version than the tree's", "Ask Wouter", *ARGS, f"{TMP.name}/server@v0.2")
    stops("another repository than the clone's", "Ask Wouter", *ARGS, "someone/else@v0.1-demo")
    stops("a bare yes", "Ask Wouter", *ARGS, "yes")
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "publish.py"), *map(str, ARGS)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    ok("--push that names nothing is a mistyped command, and sends nothing",
       r.returncode == 2 and "expected one argument" in r.stderr and git(SERVER, "rev-parse", "main") == before, r.stderr)
    ok("the script and the skill page both state the rule: his explicit yes in chat, that day",
       all("explicit yes in chat" in " ".join((ROOT / f).read_text(encoding="utf-8").split()).lower() for f in
           ("tools/publish.py", ".claude/skills/publish-skill-archives/SKILL.md")))
    F = new_clone("clone4")
    stops("nothing copied and read yet", "read the difference", "--root", S, "--variant", "uk", "--clone", F, "--push",
          said_yes)
    U = new_source("src3")
    G = new_clone("clone5")
    call(pb.main, "--root", U, "--variant", "uk", "--clone", G)
    stops("a tree still marked unreleased", "sets its version first", "--root", U, "--variant", "uk", "--clone", G,
          "--push", f"{TMP.name}/server@unreleased")
    git(S, "commit", "-q", "--allow-empty", "-m", "not merged")
    stops("a source commit that is not on origin/main", "what is merged", *ARGS, said_yes)
    git(S, "update-ref", "refs/remotes/origin/main", "HEAD")
    was, bm.VERSION = bm.VERSION, "v0.1-demo"     # as on release day, when build_manifest carries the release's name
    rc, said = call(pb.main, *ARGS, said_yes)
    bm.VERSION = was
    after = git(SERVER, "rev-parse", "main")
    ok("everything in order: pushed, the README's commit and the release on the last", rc == 0 and "PUBLISHED" in said
       and git(SERVER, "rev-parse", "main~2") == before != after, said)
    shown = {p: git(SERVER, "cat-file", "blob", f"main:{p}") for p in
             git(SERVER, "ls-tree", "-r", "--name-only", "main").decode().split("\n") if p}
    ok("the server holds the tree's exact bytes, the manifest, his README and the file of its own - nothing else",
       shown == {**skill("uk"), bm.NAME: (S / "uk" / bm.NAME).read_bytes(), "README.md": b"his new words\n",
                 "NOTES.txt": b"kept\n"}, sorted(shown))

    # AN UPLOAD THAT FAILED (Wouter, 2026-12-16: "Yes, repair it"): the release was committed in the clone and never
    # arrived. The second server takes no data until its limit is lifted, which fails the upload itself.
    SERVER = TMP / "server2.git"
    git(TMP, "init", "-q", "--bare", "-b", "main", str(SERVER))
    git(seed, "push", "-q", str(SERVER), "HEAD:main")
    C = new_clone("clone6")
    call(pb.main, "--root", S, "--variant", "uk", "--clone", C)
    git(SERVER, "config", "receive.maxInputSize", "1")
    ARGS, yes2 = ("--root", S, "--variant", "uk", "--clone", C, "--push"), f"{TMP.name}/server2@v0.1-demo"
    was, bm.VERSION = bm.VERSION, "v0.1-demo"
    rc, said = call(pb.main, *ARGS, yes2)
    ok("an upload that fails says so, and the server has nothing of it", rc == 2 and "VOID" in said and "PUBLISHED" not in
       said and git(SERVER, "rev-parse", "main") == before != git(C, "rev-parse", "HEAD"), said)
    release = git(C, "rev-parse", "HEAD")
    stops("the retry, named for another version", "Ask Wouter", *ARGS, f"{TMP.name}/server2@v0.2")
    stops("the retry, named for another repository", "Ask Wouter", *ARGS, said_yes)
    put(C, {"README.md": b"a change nobody read\n"})
    stops("the retry, with a change made since", "did not make", *ARGS, yes2)
    git(C, "checkout", "-q", "--", "README.md")
    git(C, "commit", "-q", "--allow-empty", "-m", "a commit nobody read")
    stops("the retry, with a commit made since", "nothing to publish", *ARGS, yes2)
    git(C, "reset", "-q", "--soft", "HEAD~1")
    git(SERVER, "config", "--unset", "receive.maxInputSize")
    rc, said = call(pb.main, *ARGS, yes2)
    ok("the same command again sends the release that was waiting, and makes no second one", rc == 0 and "PUBLISHED" in
       said and git(SERVER, "rev-parse", "main") == release and git(SERVER, "rev-parse", "main~1") == before, said)
    stops("once it has arrived there is nothing left", "nothing to publish", *ARGS, yes2)
    git(C, "update-ref", "refs/remotes/origin/main", before.decode().strip())      # the answer never came back
    rc, said = call(pb.main, *ARGS, yes2)
    ok("an upload that arrived, its answer lost: run again it ends well and changes nothing",
       rc == 0 and git(SERVER, "rev-parse", "main") == release == git(C, "rev-parse", "HEAD"), said)
    bm.VERSION = was

    print("\nS - this repository's own trees")
    if subprocess.run(["git", "status", "--porcelain", "--", "uk", "us"], cwd=ROOT, capture_output=True).stdout:
        print("  ----  NOT RUN: uk/ or us/ has an uncommitted change, which package.py rightly refuses. Counted as "
              "nothing; it runs on every clean checkout")
    else:
        rc, said = call(pk.main, "--out", TMP / "real")
        ok("both trees package", rc == 0 and said.count("199 files") == 2, said)
        for path in sorted((TMP / "real").glob("*.zip")):
            home = TMP / "inst"
            with zipfile.ZipFile(path) as z:
                z.extractall(home)
                top = z.namelist()[0].split("/")[0]
            run = [sys.executable, str(home / top / "scripts" / "extract_paragraphs.py"), "--help"]
            r = subprocess.run(run, capture_output=True, text=True, encoding="utf-8", errors="replace")
            ok(f"{top}: unpacked, its own install check verifies 198 of 198",
               "install verified: 198 of 198" in r.stdout + r.stderr, r.stdout + r.stderr)
            victim = home / top / "references" / "general-legal.md"
            victim.write_bytes(victim.read_bytes()[:-9])
            r = subprocess.run(run, capture_output=True, text=True, encoding="utf-8", errors="replace")
            ok(f"{top}: one file cut short, it stops with exit 3", r.returncode == 3, r.stdout + r.stderr)
            shutil.rmtree(home, onexc=onexc)
finally:
    shutil.rmtree(TMP, onexc=onexc)

print(f"RELEASE TOOLS: {CHECKED} check(s), {len(FAILED)} failure(s)")
sys.exit(1 if FAILED else 0)
