"""Stage kit, prep step: intake, words and the tight cut in one command (steps 1, 2a, 2c), plus the cutout in the
background when the plan will use words behind him or clones.

Usage : python stage_prep.py "<raw video>" [--cutout]
Output: $WD = <raw folder>/<raw name>_edit/ with source_norm.mp4, words.json, transcript.txt, tight.mp4, tight_words.json,
        keep.json, cuts.json; with --cutout, subject.webm follows (about 5 s per 1 s of video; cutout.log).
Flubs: if $WD/drops_manual.json exists it is used (step 2b). Read transcript.txt and cuts.json after this runs:
        a wrong word or a restarted sentence goes in drops_manual.json, then run this again (it is safe to re-run).
Next : python stage_plan.py "$WD" --words (word numbers), write $WD/stage.json, then stage_build.py "$WD" --preview
"""
import os as _os, subprocess as _sp, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode:  # Windows: rerun in UTF-8 mode (file text, printed symbols, tool output)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8", *_sys.argv]))
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable


def step(args):
    r = subprocess.run([PY, *map(str, args)], cwd=str(HERE), capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    print(out[-1500:])
    if r.returncode:
        print(f"CHECK FAILED: {Path(str(args[0])).name} stopped; fix the cause before going on.")
        sys.exit(1)


if __name__ == "__main__":
    raw = Path(sys.argv[1]).expanduser().resolve()
    wd = raw.parent / f"{raw.stem}_edit"
    wd.mkdir(exist_ok=True)
    if not (wd / "brand.json").exists():
        (wd / "brand.json").write_text('{"profile": "personal"}\n')
    if not (wd / "format.json").exists():
        (wd / "format.json").write_text('{"plate_share_cap": 0.4}\n')
    step(["s01_intake.py", raw, wd])
    step(["s02_transcribe.py", wd])
    step(["s02b_tightcut.py", wd])
    if "--cutout" in sys.argv:
        log = open(wd / "cutout.log", "w")
        subprocess.Popen([PY, "cutout.py", str(wd)], cwd=str(HERE), stdout=log, stderr=subprocess.STDOUT)
        print("cutout.py started in the background (subject.webm, see cutout.log)")
    print(f"CHECK PASSED: prep done. WD={wd}")
