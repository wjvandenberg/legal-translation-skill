"""test_batch_memory.py - phase 3, sub-step 3.20, registers C31, C32 and C34: what skill Step 4b's batch memory
(validate_translations.py's .validate-state.json) holds, and what skill Step 11a's audit reads from it.

ON INVENTED NOTES FILES ONLY, in a temporary directory, through the tree's own two scripts:

  1  C31  a validated paragraph rewritten counts against the cap: 36 rewritten are refused, 35 pass and are recorded
  2  C31  at skill Step 5 a rewrite no run has validated is refused, by idx; validated again, it passes
  3  C31  an unchanged file counts nothing new; a state written before the hashes is taken as it stands
  4  C31  --reset empties the memory and keeps the history, the reset recorded; the audit names it
  5  C24  a state file that cannot be read is refused, not read as empty; --reset is the way out, recorded
  6  C32  a paragraph whose whole text is a tracked deletion is counted, its English ratio-checked and audited
  7  C32  deleted text beside accepted text is ratio-checked too; a faithful one passes
  8  C34  validating a notes file that is not paragraphs.json marks no body paragraph: the cap and the audit still see them

RED FIRST: against main's scripts (--scripts <folder>) arms 1, 2, 4, 5, 6, 7 and 8 fail.

    uv run --with lxml python tests/test_batch_memory.py
    uv run --with lxml python tests/test_batch_memory.py --variant us
    uv run --with lxml python tests/test_batch_memory.py --scripts <folder>   # e.g. main's uk/scripts, for RED
"""
import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--variant", choices=("uk", "us"), default="uk")
ap.add_argument("--scripts", default=None)
args = ap.parse_args()
SCRIPTS = Path(args.scripts).resolve() if args.scripts else ROOT / args.variant / "scripts"
TMP = Path(tempfile.mkdtemp(prefix="s320-memory-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
FAIL, CHECKED = [], 0


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


def run(script, *argv):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, argv)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=ENV, timeout=300)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def rows(n, word="pays", first=0):
    return [{"idx": i, "text": f"De huurder betaalt post {i} aan de verhuurder.",
             "en": f"The tenant {word} item {i} to the landlord."} for i in range(first, first + n)]


def write(d, notes, name="paragraphs.json"):
    d.mkdir(exist_ok=True)
    (d / name).write_bytes(json.dumps(notes, ensure_ascii=False, indent=1).encode("utf-8"))
    return d / name


def state(d):
    return json.loads((d / ".validate-state.json").read_text(encoding="utf-8"))


def audit(d):
    """Skill Step 11a's lines for skill Step 4 + 4b alone."""
    _rc, said = run("verify_diligence.py", d, "--report-only")
    at = said.find("Step 4 + 4b")
    return said[at:said.find("\n  [", at)] if at >= 0 else said[-300:]


VT = "validate_translations.py"
CAP = "per-batch cap exceeded"
print("=" * 96)
print(f"SUB-STEP 3.20 - the batch memory (registers C31, C32, C34)  [{args.variant}]"
      + (f"  scripts: {args.scripts}" if args.scripts else ""))
print("=" * 96)

# 1-3 --------------------------------------------------------------------------------------------- C31, the rewrite
d = TMP / "rewrite"
for n in (35, 36):
    f = write(d, rows(n))
    rc, said = run(VT, f)
    assert rc == 0, said
rc, said = run(VT, f)
ok("3  unchanged: nothing new counted", rc == 0 and state(d)["history"][-1]["count"] == 0, said[-200:])
before = state(d)
write(d, rows(36, "owes"))
rc, said = run(VT, f)
ok("1  36 validated paragraphs rewritten in one pass: refused at the cap", rc == 2 and CAP in said, f"rc {rc}")
ok("1  ...and the refusal writes no state", state(d) == before)
write(d, rows(35, "owes") + rows(1, first=35))
rc, said = run(VT, f)
h = state(d)["history"][-1]
ok("1  35 rewritten pass, counted and recorded as rewritten",
   rc == 0 and h["count"] == 35 and h.get("rewritten") == list(range(35)), f"rc {rc}, {h}")
two = rows(36, "owes")
two[35], two[4]["en"] = rows(1, first=35)[0], "The tenant settles item 4 with the landlord."
write(d, two)
rc, said = run(VT, f, "--final-pass")
ok("2  skill Step 5: one rewrite not validated again is refused, that idx alone named",
   rc == 2 and "changed since it was validated: idx 4\n" in said, f"rc {rc}: {said[-400:]}")
run(VT, f)
rc, said = run(VT, f, "--final-pass")
ok("2  ...validated again, it passes", rc == 0, said[-300:])
d = TMP / "old"
f = write(d, rows(36))
(d / ".validate-state.json").write_text(json.dumps({"validated_indices": list(range(36)), "history": [
    {"timestamp": "2020-01-01T00:00:00Z", "count": 35, "indices": list(range(35))},
    {"timestamp": "2020-01-01T00:00:00Z", "count": 1, "indices": [35]}]}), encoding="utf-8")
rc, said = run(VT, f, "--final-pass")
ok("3  a state from before the hashes is taken as it stands", rc == 0, f"rc {rc}: {said[-300:]}")

# 4-5 ------------------------------------------------------------------------------------- C31 and C24, the reset
d = TMP / "reset"
f = write(d, rows(30))
run(VT, f)
rc, said = run(VT, f, "--reset")
s = state(d)
ok("4  --reset empties the memory, keeps the history and records itself",
   rc == 0 and s["validated_indices"] == [] and len(s["history"]) == 2 and s["history"][0]["count"] == 30
   and s["history"][1].get("reset") is True, f"rc {rc}, {str(s)[:300]}")
rc, said = run(VT, f, "--final-pass")
ok("4  ...so skill Step 5 refuses every paragraph until validated again", rc == 2 and "idx 0, 1, 2" in said, f"rc {rc}")
run(VT, f)
said = audit(d)
ok("4  ...and the audit names the reset", "1 reset(s)" in said and "all 30 declared paragraphs validated" in said, said)
d = TMP / "damaged"
f = write(d, rows(3))
run(VT, f)
(d / ".validate-state.json").write_text('{"validated_indices": [0, 1', encoding="utf-8")
rc, said = run(VT, f)
ok("5  a state file that cannot be read is refused, not read as empty",
   rc == 2 and "cannot be read" in said and "--reset" in said, f"rc {rc}: {said[-300:]}")
rc, said = run(VT, f, "--reset")
ok("5  ...and --reset starts it again, saying so in the history",
   rc == 0 and "could not be read" in str(state(d)["history"]), f"rc {rc}")

# 6-7 ------------------------------------------------------------------------------------------- C32, deleted text
GONE = "De huurder betaalt bovendien een boete aan de verhuurder wanneer hij de sleutel niet tijdig teruggeeft."
LOST, KEPT = "The tenant pays.", "The tenant also pays the landlord a penalty if it does not return the key in time."


def deleted(text, en, en_deleted, segments=None):
    p = {"idx": 3, "text": text, "deleted_text": GONE, "has_track_changes": True, "en": en, "en_deleted": en_deleted}
    return dict(p, en_segments=segments) if segments else p


d = TMP / "deleted"
f = write(d, rows(3) + [deleted("", None, LOST)])
rc, said = run(VT, f)
ok("6  a paragraph that is all deletion is counted", "Total non-empty paragraphs: 4" in said, said[:400])
ok("6  ...and its truncated English blocks, named as deleted text", rc == 2 and "idx 3 (deleted text)" in said, f"rc {rc}")
write(d, rows(3) + [deleted("", None, None)])
rc, said = run(VT, f)
ok("6  ...with no English it is missing", rc == 1 and "Missing translation: 1" in said, f"rc {rc}")
said = audit(d)
write(d, rows(3) + [deleted("", None, KEPT)])
rc, said = run(VT, f, "--final-pass")
ok("6  ...unvalidated, skill Step 5 refuses it by idx", rc == 2 and "skill Step 4b: idx 3\n" in said, f"rc {rc}")
said = audit(d)
ok("6  ...and the audit reports it missing", "1 of 4 declared paragraphs missing" in said, said)
rc, said = run(VT, f)
ok("6  ...a faithful one passes and is recorded", rc == 0 and state(d)["validated_indices"] == [0, 1, 2, 3], f"rc {rc}")
said = audit(d)
ok("6  ...and the audit counts it", "all 4 declared paragraphs validated" in said, said)
write(d, rows(3) + [deleted("", None, None, [{"type": "del", "en": KEPT}])])
rc, said = run(VT, f)
ok("6  ...its English given by segment alone is read as such", rc == 0 and "Missing translation: 0" in said, f"rc {rc}")
d = TMP / "both"
f = write(d, rows(3) + [deleted("De huurder vertrekt.", "The tenant leaves.", LOST)])
rc, said = run(VT, f)
ok("7  deleted text beside accepted text: truncated English blocks", rc == 2 and "idx 3 (deleted text)" in said,
   f"rc {rc}")
write(d, rows(3) + [deleted("De huurder vertrekt.", "The tenant leaves.", KEPT)])
rc, said = run(VT, f)
ok("7  ...a faithful one passes", rc == 0, said[-300:])

phantom = dict(deleted("De huurder vertrekt.", "The tenant leaves.", "a penalty"),
               deleted_text="een boete" + GONE,
               tc_segments=[{"type": "regular", "text": "De huurder vertrekt."}, {"type": "del", "text": "een boete"},
                            {"type": "ins_then_del", "text": GONE}])
write(d, rows(3) + [phantom])
rc, said = run(VT, f)
ok("7  ...text inserted and then deleted has a segment of its own, and is not read as truncation", rc == 0, said[-300:])

# 8 ------------------------------------------------------------------------------------- C34, a state per notes file
d = TMP / "notes"
g = write(d, rows(30), "footnotes_capture.json")
rc, said = run(VT, g)
ok("8  a footnotes file validates", rc == 0, said[-300:])
f = write(d, rows(50))
rc, said = run(VT, f)
ok("8  ...and 50 body paragraphs are still refused at the cap", rc == 2 and CAP in said, f"rc {rc}")
write(d, rows(30))
said = audit(d)
ok("8  ...and the audit does not take the footnotes for the body", "all 30 declared" not in said, said)
rc, said = run(VT, g)
ok("8  ...the footnotes keep their own count", rc == 0 and "new indices" not in said, said[-200:])
write(d, rows(40, "owes"), "footnotes_capture.json")
rc, said = run(VT, g)
ok("8  ...and their own cap", rc == 2 and CAP in said, f"rc {rc}")
run(VT, f)
said = audit(d)
ok("8  ...the body validated, the audit passes", "all 30 declared paragraphs validated" in said, said)

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for x in FAIL:
    print(f"    XX  {x}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
