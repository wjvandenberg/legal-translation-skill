# -*- coding: utf-8 -*-
"""drift_probe.py - sub-step 20.1 of PLAN-2-step-b.md section 3.20: THE DRIFT'S EFFECT ON A DELIVERED FILE, MEASURED.

WHAT IT ASKS. The two skill trees, uk/ and us/, have drifted apart (the parity check holds 493 known divergences in
tests/baselines/known-divergences.json). Does that drift change what a user is DELIVERED? The variant flag is meant
to be the only thing that makes the two trees' output differ, so this probe holds the flag fixed and swaps the tree:

  for every frozen workdir it can reach (Wouter, 2026-12-04, question 5), the mechanical half -- apply,
  post_process, reorder, repack -- runs FOUR times: the uk tree at flag uk, the us tree at flag uk, the uk tree at
  flag us, the us tree at flag us (question 4). The deliverables are compared TREE AGAINST TREE AT THE SAME FLAG,
  every output by content: the document body after reorder, post_process's journal, every member of the repacked
  .docx, and each script's exit code and the gate that stopped repack, if one did.

TRACED, NOT ONLY COUNTED. A difference found at a flag is traced to the parity items by building HYBRID trees:
the uk tree with some COMPONENTS taken from the us tree. A component is one script the parity baseline names
(the six scripts with executable drift), or the two lexicon folders together (references/ and sub-lexicons/, where
the dictionary-row items live). Then:
  * UNION - the uk tree with every component taken from us. If its outputs equal the us tree's, every byte of the
    difference lives in the parity items; any output still differing is UNTRACED, and the acceptance is 0 untraced.
  * LEAVE ONE OUT - the union with one component put back to uk's. A component whose return moves the outputs
    CONTRIBUTES to the difference; the report names each contributor per document and flag.

TWO CONTROLS, BOTH MUST FIRE, ELSE THE RUN IS VOID (exit 2), NEVER CLEAN:
  * DETERMINISM - on every document the us tree is run twice at flag uk and the uk tree twice at flag us; a chain
    that does not reproduce its own bytes would report its noise as drift.
A pair where either tree's apply produced no document was never compared, and makes the run VOID, never a zero.
  * A PLANTED RULE-TABLE DIFFERENCE, ONE PER FLAG - a copy of the us tree whose post_process.py carries one extra
    rule at the head of THE spelling table that flag uses (UK_SPELLING at flag uk, US_SPELLING at flag us), and
    nowhere else; against the us tree it must differ on at least one document at its flag, and its
    trace must name post_process.py and nothing else.

WHAT IT CANNOT REACH, SAID HERE SO A ZERO IS NOT READ AS COVERAGE: the side parts (headers, footers, comments,
footnotes, endnotes, glossary) are the frozen run's own translated parts, the same bytes for every tree, so drift in
the scripts that MAKE them (skill Step 8) is outside this chain; skill Step 9's quality_check is a report, not a
deliverable, and is not run; nothing declares a source language, so the language-dependent checks run undeclared.

CONFIDENTIALITY (CLAUDE.md section 5.6). The frozen workdirs and the corpus hold client text. This probe prints doc-
ids, flags, script and part names and COUNTS, never a byte of document text, a filename or a path under the logs
folder; every copy it makes lives in one temporary folder, deleted at the end. Nothing is ever rendered or viewed.
It edits nothing in uk/ or us/: both trees are read from a git revision (--rev, default HEAD) into that folder.

    uv run --with lxml python tools/drift_probe.py                    # every reachable workdir
    uv run --with lxml python tools/drift_probe.py --doc D07 --doc D02
    uv run --with lxml python tools/drift_probe.py --json temp/s1209_drift_probe.json

Exit 0: every difference traced and both controls fired. 1: an untraced difference. 2: VOID.
"""
import argparse
import difflib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

ROOT = Path(__file__).resolve().parent.parent
TREES = ("uk", "us")
FLAGS = ("uk", "us")
LEXICON_FOLDERS = ("references", "sub-lexicons")
LEXICONS = "lexicon folders"
BASELINE = ROOT / "tests" / "baselines" / "known-divergences.json"
DOC_ID = re.compile(r"\bD\d{2}B?\b")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
INPUTS = ("paragraphs.json", ".validate-state.json", "comments_translations.json", "headers_footers.json",
          "_boldmap.json", "footnotes_translations.json", "endnotes_translations.json", "glossary_translations.json")
# Which gate stopped repack, by the fixed text of its own refusal - the label is printed, never repack's output.
REPACK_GATES = (("lexicon", "lexicon_compliance.py --stage pre-repack returned exit code"),
                ("validate_apply", "validate_apply.py --strict (post-modification check) returned exit code"),
                ("glossary", "and --glossary was not supplied"),
                ("headers/footers", "original (untranslated) headers/footers"),
                ("integrity", "failed its own integrity checks"),
                ("zwsp-survived", "U+200B SURVIVED THE SCRUB"),
                ("remnant", "SOURCE-LANGUAGE REMNANT"),
                ("delivered", "THE DELIVERED-DOCUMENT CHECK REFUSED THIS DELIVERY"))
# The planted control: one rule added at the head of the ONE spelling table of post_process.py that a flag uses. A word
# every English body carries, rewritten to a form no table holds, so the control can only stay silent if the
# comparison is blind - or if the flag does not read the table this says it reads.
PLANT_TABLES = {"uk": "UK_SPELLING = [", "us": "US_SPELLING = ["}
PLANT_RULE = "    (r'\\bthe\\b', 'thhe'),  # drift_probe's planted control"


# ---------------------------------------------------------------------------------------------- pure logic (tested)

def differing(a, b):
    """The output keys whose bytes differ between two runs' outputs (a key present in one only counts)."""
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def trace(run, components):
    """Trace the difference between tree A and tree B at one flag to COMPONENTS.

    `run(spec)` returns one run's outputs: spec "A" the first tree, "B" the second, or a frozenset of components
    meaning tree A with those components taken from tree B. Returns a dict:
      differs      the output keys where A and B differ (empty: no drift at this flag)
      untraced     the keys where A-with-every-component-from-B still differs from B (the acceptance: empty)
      contributors the components whose return to A's copy, alone, moves the union's outputs
    """
    out_a, out_b = run("A"), run("B")
    diff = differing(out_a, out_b)
    result = {"differs": diff, "untraced": [], "contributors": []}
    if not diff:
        return result
    every = frozenset(components)
    out_u = run(every)
    result["untraced"] = differing(out_u, out_b)
    for c in sorted(components):
        if differing(run(every - {c}), out_u):
            result["contributors"].append(c)
    if not result["untraced"] and not result["contributors"]:
        # Traced, but no ONE component is necessary: two or more each cause the same difference alone.
        result["contributors"] = ["jointly, no single component"]
    return result


def components_from_baseline(baseline):
    """The components the parity baseline names: each script file it holds an item for, and the lexicon folders
    if it holds any item there. Returns (components, {component: item count})."""
    per = {}
    for item in baseline["divergences"]:
        path = item["key"].split("::", 1)[0]
        parts = path.split("/")
        if parts[0] in TREES:          # a within-tree item names its tree first: uk/sub-lexicons/...
            parts = parts[1:]
        comp = LEXICONS if parts[0] in LEXICON_FOLDERS else "/".join(parts)
        per[comp] = per.get(comp, 0) + 1
    return sorted(per), per


def plant(source, flag):
    """post_process.py's text with the planted rule at the head of the spelling table `flag` uses, and nowhere else.
    Raises ValueError unless both tables' openings appear exactly once - a plant that lands nowhere, or lands where
    the other table may be read, is no control."""
    for head in PLANT_TABLES.values():
        if source.count(head) != 1:
            raise ValueError(f"{head!r} appears {source.count(head)} times, not once")
    for head in (PLANT_TABLES[flag],):
        if source.count(head) != 1:
            raise ValueError(f"{head!r} appears {source.count(head)} times, not once")
        source = source.replace(head, head + "\n" + PLANT_RULE)
    return source


def paragraphs_differing(a, b):
    """How many paragraphs of two document.xml bodies differ, by a sequence match of their serialised w:p elements -
    a count, never the text."""
    from lxml import etree

    def paras(x):
        # every w:p, a nested one (a text box's) included, each serialised whole by lxml - no regex across elements
        return [etree.tostring(p) for p in etree.fromstring(x).iter(f"{{{W}}}p")] if x else []
    pa, pb = paras(a), paras(b)
    n = 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, pa, pb, autojunk=False).get_opcodes():
        if tag != "equal":
            n += max(i2 - i1, j2 - j1)
    return n


# ---------------------------------------------------------------------------------------------- the corpus run

def git(*a, **kw):
    return subprocess.run(["git", *a], cwd=str(ROOT), capture_output=True, check=True, **kw)


def materialise(rev, tree, dest):
    """Every file git holds under `tree`/ at `rev`, written into dest by its blob's bytes. Returns the count."""
    names = git("ls-tree", "-r", "-z", "--name-only", rev, f"{tree}/").stdout.split(b"\0")
    names = [n.decode("utf-8") for n in names if n]
    batch = "".join(f"{rev}:{n}\n" for n in names).encode("utf-8")
    raw = git("cat-file", "--batch", input=batch).stdout
    pos = 0
    for n in names:
        header_end = raw.index(b"\n", pos)
        size = int(raw[pos:header_end].split()[2])
        body = raw[header_end + 1: header_end + 1 + size]
        pos = header_end + 1 + size + 1
        out = dest / n[len(tree) + 1:]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(body)
    return len(names)


def hybrid(base, other, taken, dest):
    """A copy of tree `base` with each component in `taken` replaced by `other`'s copy."""
    shutil.copytree(base, dest)
    for c in taken:
        if c == LEXICONS:
            for folder in LEXICON_FOLDERS:
                shutil.rmtree(dest / folder)
                shutil.copytree(other / folder, dest / folder)
        else:
            shutil.copyfile(other / c, dest / c)
    return dest


def run(cmd, timeout=900):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          cwd=str(ROOT), env=ENV, timeout=timeout)


def side_parts(wd, d):
    """repack's side-part flags from the parts the frozen run kept in final/word - the same bytes for every tree. A
    glossary the original carries and the run did not keep is passed as the original's (the keep-as-is route)."""
    fw, out = wd / "final" / "word", []
    hf = sorted(p for p in fw.glob("*.xml") if re.match(r"(header|footer)\d+\.xml$", p.name)) if fw.is_dir() else []
    if hf:
        (d / "hf" / "word").mkdir(parents=True, exist_ok=True)
        for p in hf:
            shutil.copyfile(p, d / "hf" / "word" / p.name)
        out += ["--headers-footers-dir", str(d / "hf")]
    for flag, name in (("--comments", "comments.xml"), ("--footnotes", "footnotes.xml"),
                       ("--endnotes", "endnotes.xml"), ("--numbering", "numbering.xml")):
        if (fw / name).is_file():
            shutil.copyfile(fw / name, d / name)
            out += [flag, str(d / name)]
    gl = d / "glossary.xml"
    if (fw / "glossary" / "document.xml").is_file():
        shutil.copyfile(fw / "glossary" / "document.xml", gl)
    else:
        with zipfile.ZipFile(d / "src.docx") as z:
            if "word/glossary/document.xml" in z.namelist():
                gl.write_bytes(z.read("word/glossary/document.xml"))
    return out + (["--glossary", str(gl)] if gl.is_file() else [])


def chain(tree, flag, wd, src, d):
    """apply -> post_process -> reorder -> repack with `tree`'s scripts at `flag`, in d. Returns the outputs by
    content, each script's exit code and repack's gate label among them."""
    from read_receipt import file_receipt
    from keep_declarations import write_keep_declarations
    scripts, py = tree / "scripts", ["uv", "run", "--with", "lxml", "python"]
    (d / "final" / "word").mkdir(parents=True)
    shutil.copyfile(src, d / "src.docx")
    for name in INPUTS:
        if (wd / name).is_file():
            shutil.copyfile(wd / name, d / name)
    xml = d / "final" / "word" / "document.xml"
    file_receipt(d / "paragraphs.json", tree)
    out = {"rc:apply": str(run(py + [str(scripts / "apply_translations_textmatch.py"), str(d / "src.docx"),
                                     str(d / "paragraphs.json"), str(xml)]).returncode).encode()}
    if not xml.is_file():
        return out
    out["rc:post_process"] = str(run(py + [str(scripts / "post_process.py"), str(xml), "--fix", "--variant",
                                           flag]).returncode).encode()
    out["rc:reorder"] = str(run(py + [str(scripts / "reorder_definitions.py"), "--doc", str(xml)]).returncode).encode()
    sides = side_parts(wd, d)
    gl = d / "glossary.xml"
    if not (d / "glossary_translations.json").is_file() and gl.is_file():
        with zipfile.ZipFile(d / "src.docx") as z:
            if "word/glossary/document.xml" in z.namelist() and z.read("word/glossary/document.xml") == gl.read_bytes():
                write_keep_declarations(d / "src.docx", d, scripts, kinds={"glossary"})
    rp = run(py + [str(scripts / "repack_docx.py"), str(d / "src.docx"), str(xml), str(d / "delivered.docx"),
                   "--paragraphs", str(d / "paragraphs.json"), "--variant", flag] + sides)
    said = (rp.stdout or "") + (rp.stderr or "")
    out["rc:repack"] = str(rp.returncode).encode()
    out["gate:repack"] = next((label for label, marker in REPACK_GATES if marker in said),
                              "none" if rp.returncode == 0 else "unrecognised").encode()
    out["body:document.xml"] = xml.read_bytes()
    journal = d / "post_process_journal.json"
    out["journal"] = journal.read_bytes() if journal.is_file() else None
    if (d / "delivered.docx").is_file():
        with zipfile.ZipFile(d / "delivered.docx") as z:
            for name in sorted(z.namelist()):
                out["docx:" + name] = z.read(name)
    return out


def match_source(wd, notes, corpus):
    """The SOURCE .docx, chosen by which candidate reproduces the notes' `text` -- never by name."""
    from lxml import etree
    wanted = {(e.get("text") or "").strip() for e in notes if isinstance(e, dict) and (e.get("text") or "").strip()}
    best, frac = None, 0.0
    for group in [sorted(wd.glob("*.docx"))] + [sorted(c.glob("*.docx")) for c in corpus]:
        for cand in group:
            try:
                with zipfile.ZipFile(cand) as z:
                    root = etree.fromstring(z.read("word/document.xml"))
            except Exception:
                continue
            texts = set()
            for p in root.iter(f"{{{W}}}p"):
                pieces = []
                for el in p.iter():
                    if el.tag == f"{{{W}}}t" and el.text:
                        pieces.append(el.text)
                    elif el.tag == f"{{{W}}}br" and el.get(f"{{{W}}}type", "") != "page":
                        pieces.append("\n")
                texts.add("".join(pieces).strip())
            if wanted:
                f = len(wanted & texts) / len(wanted)
                if f > frac:
                    best, frac = cand, f
        if frac >= 0.9:
            break
    return (best, frac) if best is not None and frac >= 0.5 else (None, frac)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--doc", action="append", help="limit to these doc-ids")
    ap.add_argument("--rev", default="HEAD", help="the revision both trees are read from (default HEAD)")
    ap.add_argument("--json", help="write the counts (doc-ids, flags, names, counts only) to this file")
    args = ap.parse_args()
    sys.path.insert(0, str(ROOT / "tools"))
    sys.path.insert(0, str(ROOT / "tests"))
    from sibling_dirs import corpus_dirs, logs_dir

    rev = git("rev-parse", "--short", args.rev).stdout.decode().strip()
    print(f"SUB-STEP 20.1 - the drift probe: each tree at each flag, tree against tree at the same flag  [rev {rev}]")
    print("=" * 110)
    logs = logs_dir()
    if not logs.is_dir():
        print("VOID - the logs folder is not reachable from this clone; said rather than reported clean.")
        return 2
    workdirs = sorted({p.parent for p in logs.rglob("paragraphs.json")})
    corpus = corpus_dirs()
    components, per = components_from_baseline(json.loads(BASELINE.read_text(encoding="utf-8")))
    print(f"  frozen workdirs enumerated: {len(workdirs)} · corpus folders reachable: {len(corpus)}"
          + (f" · limited to {' '.join(args.doc)}" if args.doc else ""))
    print(f"  components from the parity baseline ({sum(per.values())} items): "
          + " · ".join(f"{c} {per[c]}" for c in components))

    tmp = Path(tempfile.mkdtemp(prefix="drift-probe-"))
    void, record, rows, untraced_total, k = [], {"rev": rev, "documents": {}}, [], 0, 0
    where = {}
    try:
        trees = {}
        for t in TREES:
            n = materialise(rev, t, tmp / f"tree-{t}")
            trees[t] = tmp / f"tree-{t}"
            print(f"  tree {t}: {n} files read from {rev}")
        planted = {}
        for flag in FLAGS:
            planted[flag] = hybrid(trees["us"], trees["us"], (), tmp / f"tree-planted-{flag}")
            pp = planted[flag] / "scripts" / "post_process.py"
            pp.write_bytes(plant(pp.read_bytes().decode("utf-8"), flag).encode("utf-8"))
        hybrids = {}

        def tree_for(base, taken):
            key = (str(base), tuple(sorted(taken)))
            if key not in hybrids:
                hybrids[key] = hybrid(base, trees["us"], key[1], tmp / f"hybrid-{len(hybrids):03d}")
            return hybrids[key]

        def one_run(tree, flag, wd, src):
            nonlocal k
            k += 1
            return chain(tree, flag, wd, src, tmp / f"run-{k:04d}")

        def runner_for(a_tree, flag, wd, src):
            cache = {}

            def runner(spec):
                if spec not in cache:
                    tree = a_tree if spec == "A" else trees["us"] if spec == "B" else tree_for(a_tree, spec)
                    cache[spec] = one_run(tree, flag, wd, src)
                return cache[spec]
            return runner, cache

        for n, wd in enumerate(workdirs):
            ids = DOC_ID.findall(str(wd.relative_to(logs)))
            did = ids[-1] if ids else f"D??{n}"
            key = did if did not in record["documents"] else f"{did}#{n}"
            if args.doc and did not in args.doc:
                continue
            try:
                notes = json.loads((wd / "paragraphs.json").read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                void.append(f"{key}: notes unreadable ({type(exc).__name__})")
                continue
            src, frac = match_source(wd, notes, corpus)
            if src is None:
                void.append(f"{key}: no source matched (best {frac:.0%})")
                continue
            where[key] = (wd, src)
            doc = record["documents"][key] = {"flags": {}, "control": {}}
            for flag in FLAGS:
                runner, cache = runner_for(trees["uk"], flag, wd, src)
                res = trace(runner, components)
                a, b = cache["A"], cache["B"]
                untraced_total += len(res["untraced"])
                row = {"outputs": len(set(a) | set(b)), "differ": len(res["differs"]), "members": res["differs"],
                       "paragraphs": paragraphs_differing(a.get("body:document.xml"), b.get("body:document.xml")),
                       "gate": [a.get("gate:repack", b"-").decode(), b.get("gate:repack", b"-").decode()],
                       "untraced": res["untraced"], "contributors": res["contributors"]}
                doc["flags"][flag] = row
                print(f"  {key:6} flag {flag}: {row['differ']:3d} of {row['outputs']:3d} outputs differ uk-tree vs "
                      f"us-tree · {row['paragraphs']} paragraph(s) of the body · repack uk {row['gate'][0]} / us "
                      f"{row['gate'][1]} · contributors: {', '.join(row['contributors']) or '-'} · untraced "
                      f"{len(row['untraced'])}")
                if row["differ"]:
                    print(f"           differing: {', '.join(row['members'])}")
                if res["untraced"]:
                    print(f"           UNTRACED: {', '.join(res['untraced'])}")
                # A pair neither of whose runs produced a body was never compared: VOID, never a zero.
                for side, outs in (("uk", a), ("us", b)):
                    if "body:document.xml" not in outs:
                        void.append(f"{key} flag {flag}: the {side} tree's apply produced no document - not reached")
                row["delivered"] = "docx:word/document.xml" in a and "docx:word/document.xml" in b
                # Determinism, both trees: the us tree re-run at flag uk, the uk tree re-run at flag us.
                again = one_run(trees["us"] if flag == "uk" else trees["uk"], flag, wd, src)
                noise = differing(again, b if flag == "uk" else a)
                doc.setdefault("determinism", {})[flag] = len(noise)
                if noise:
                    void.append(f"{key}: the {'us' if flag == 'uk' else 'uk'} tree at flag {flag} did not reproduce "
                                f"its own outputs ({len(noise)} differ: {', '.join(noise)})")
                doc["control"][flag] = len(differing(one_run(planted[flag], flag, wd, src), b))
            rows.append(key)

        # The control's trace, on the first document where the plant fired at each flag: the planted tree (A) against
        # the us tree (B), whose one differing component is post_process.py. It must name that and nothing else.
        print("-" * 110)
        print("  CONTROLS")
        det = [record["documents"][r]["determinism"] for r in rows]
        print(f"  determinism: the us tree re-run at flag uk and the uk tree at flag us, on {len(det)} of {len(rows)} "
              f"document(s); {sum(1 for x in det if not any(x.values()))} reproduced every output both times")
        for flag in FLAGS:
            fired = [r for r in rows if record["documents"][r]["control"][flag]]
            print(f"  planted rule, flag {flag}: fired on {len(fired)} of {len(rows)} document(s)")
            if not fired:
                void.append(f"the planted rule-table difference did not fire at flag {flag}")
                continue
            wd, src = where[fired[0]]
            runner, _ = runner_for(planted[flag], flag, wd, src)
            res = trace(runner, ["scripts/post_process.py"])
            ok = res["differs"] and not res["untraced"] and res["contributors"] == ["scripts/post_process.py"]
            print(f"  planted rule's trace on {fired[0]}, flag {flag}: contributors {res['contributors']} · untraced "
                  f"{len(res['untraced'])} -> {'FIRED AND TRACED' if ok else 'NOT TRACED'}")
            if not ok:
                void.append(f"the planted difference's trace at flag {flag} did not name post_process.py alone")
        record.update(runs=k, reached=len(rows), enumerated=len(workdirs), untraced=untraced_total, void=void)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        print(f"  temporary folder removed: {not tmp.exists()}")

    print("=" * 110)
    pairs = sum(1 for r in rows for f in FLAGS if record["documents"][r]["flags"][f]["differ"])
    delivered = sum(1 for r in rows for f in FLAGS if record["documents"][r]["flags"][f]["delivered"])
    print(f"  {len(rows)} of {len(workdirs)} workdirs reached · {k} chain runs · {pairs} of {2 * len(rows)} "
          f"document-flag pairs differ tree against tree · untraced outputs {untraced_total}")
    print(f"  {delivered} of {2 * len(rows)} pairs reached a delivered file in both trees; the other "
          f"{2 * len(rows) - delivered} lacked one in at least one tree (a repack gate): body, journal, exit codes")
    if args.json:
        Path(args.json).write_text(json.dumps(record, indent=1), encoding="utf-8", newline="\n")
    if void or not rows:
        print("VOID - " + ("; ".join(void) if void else "no document reached"))
        return 2
    print("RESULT: " + ("PASS - every difference traced to a parity item, both controls fired" if not untraced_total
                        else f"FAIL - {untraced_total} untraced output(s)"))
    print("DRIFT PROBE COMPLETE")
    return 0 if not untraced_total else 1


if __name__ == "__main__":
    sys.exit(main())
