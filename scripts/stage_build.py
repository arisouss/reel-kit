"""Stage kit, build step . One command for the storyboard preview, one for the final.

Usage : python stage_build.py "$WD" --preview half-size render with sound + one storyboard sheet (show both to the user and wait for their OK)
        python stage_build.py "$WD" --final full render, real sounds, -14 LUFS, checks -> $WD/stage/final.mp4
Input : $WD/stage.json (+ everything stage_plan.py reads), $WD/source_norm.mp4 and $WD/keep.json for the real hold after the
        last word, optional $WD/privacy_boxes.json {"name": [x, y, w, h, t0]} (blurred in the hold too), $WD/subject.webm
        when stage.json uses "behind" effects (run cutout.py first).
Output: $WD/stage/preview.mp4 + storyboard.png, or $WD/stage/final.mp4, plus $WD/stage/sfx_used.json .
Runs about 1 to 2 minutes for a preview and 3 to 5 for a final on the Mac: run it in the background.
"""
import os as _os, subprocess as _sp, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode:  # Windows: rerun in UTF-8 mode (file text, printed symbols, tool output)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8", *_sys.argv]))
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

from common import FFMPEG, NODE, REMOTION, SOUNDS, fail, load, ok, probe, save
from stage_plan import FPS, build, table

SKILL = Path(__file__).resolve().parent.parent
FF = str(FFMPEG)
KIT = load(SKILL / "assets" / "sfx" / "kit.json")["sounds"]


def sh(args):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    if r.returncode:
        fail(f"{Path(str(args[0])).name} failed:\n{r.stderr[-600:]}")
    return r


def lufs(p):
    e = subprocess.run([FF, "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    i = float(e.split("Integrated loudness:")[1].split("I:")[1].split("LUFS")[0])
    tp = float(e.split("True peak:")[1].split("Peak:")[1].split("dBFS")[0])
    return i, tp


def onset(path):
    """Seconds of near-silence at the start of a sound file, so the hit (not the file start) lands on the frame."""
    raw = subprocess.run([FF, "-v", "error", "-i", str(path), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout
    a = np.abs(np.frombuffer(raw, np.float32))
    idx = np.argmax(a > 10 ** (-35 / 20)) if len(a) and a.max() > 10 ** (-35 / 20) else 0
    return round(max(0.0, idx / 48000 - 0.005), 3)


def find_spikes(path, skip=(), ratio_db=14, floor=0.3):
    """Clicks: a 3 ms burst at least 14 dB over the median of the 20 ms either side, and not quiet .
    Tuned on the stage kit test: the ducker click measured 15 to 18 dB, his loudest consonants 10 to 13 dB."""
    raw = subprocess.run([FF, "-v", "error", "-i", str(path), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.float32)
    w = 144
    n = len(a) // w
    A = a[:n * w].reshape(n, w)
    r = np.sqrt((A ** 2).mean(axis=1)) + 1e-6
    pk = np.abs(A).max(axis=1)
    out = []
    for h in range(9, n - 9):
        if pk[h] < floor:
            continue
        nb = np.median(np.r_[r[h - 8:h - 1], r[h + 2:h + 9]])
        if 20 * np.log10(r[h] / nb) >= ratio_db:
            t = round(h * w / 48000, 3)
            if any(-0.03 <= t - k <= 0.45 for k in skip):  # a planned sound effect is meant to be sharp
                continue
            if not out or t - out[-1] > 0.1:
                out.append(t)
    return out


def peak_delay(path, on):
    """Seconds from the trimmed start to the loudest point: the hit people hear (a click file peaks 0.135 s in)."""
    raw = subprocess.run([FF, "-v", "error", "-i", str(path), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout
    a = np.abs(np.frombuffer(raw, np.float32))
    return round(min(0.2, max(0.0, int(np.argmax(a[:48000])) / 48000 - on)), 3)


def src_time(wd, t):
    """Tight-video time -> source_norm time (keep.json segments)."""
    segs = load(wd / "keep.json")["segments"]
    seg = next((s for s in segs if s["tight_start"] <= t <= s["tight_end"] + 0.05), segs[-1])
    return seg["start"] + (t - seg["tight_start"])


def blur_chain(boxes, label_in, label_out):
    fc = [f"[{label_in}]split={len(boxes) + 1}[b0]" + "".join(f"[p{i}]" for i in range(len(boxes)))]
    prev = "b0"
    for i, b in enumerate(boxes):
        x, y, w, h = b[:4]
        X, Y = max(0, x - 40), max(0, y - 40)
        Wd, Hd = min(1080 - X, w + 80), min(1920 - Y, h + 80)
        fc.append(f"[p{i}]crop={Wd}:{Hd}:{X}:{Y},gblur=sigma=28,crop={w}:{h}:{x - X}:{y - Y}[q{i}];[{prev}][q{i}]overlay={x}:{y}[o{i}]")
        prev = f"o{i}"
    fc.append(f"[{prev}]null[{label_out}]")
    return ";".join(fc)


def make_tail(wd, plan, out):
    """/ the real footage after his last word (never a frozen frame), slowed at most to 0.8x if the take is short."""
    need = plan["tail"]["frames"] / FPS
    spec = load(wd / "stage.json")
    if spec.get("hold_from"):  # {"file": "takes/t02/source_norm.mp4", "t": 20.10}: the raw take that really has the pause after the line
        src = wd / spec["hold_from"]["file"]
        s0 = spec["hold_from"]["t"]
        avail = float(probe(src)["format"]["duration"]) - s0 - 0.04
    else:
        src = wd / "source_norm.mp4"
        s0 = src_time(wd, plan["tail"]["from"] / FPS)
        avail = float(probe(src)["format"]["duration"]) - s0 - 0.04
        allw = load(wd / "tight_words.json")["words"]
        L = spec.get("last_word", len(allw) - 1)
        if L + 1 < len(allw):  # he keeps talking after the last kept word: the hold stops before the next word starts
            avail = min(avail, allw[L + 1]["start"] - 0.08 - allw[L]["end"])
    if avail < 0.3:
        print("WARNING: the take ends right after the last word; the hold reuses the last frames . Next shoot: hold 1 s after the last line.")
        s0, avail = max(0.0, s0 - 0.3), 0.3
    take = min(need, avail)
    slow = max(1.0, min(1.25, need / take))
    boxes = list(load(wd / "privacy_boxes.json").values()) if (wd / "privacy_boxes.json").exists() else []
    vf = (blur_chain(boxes, "0:v", "bl") + ";[bl]") if boxes else "[0:v]"
    vf += f"setpts={slow:.4f}*PTS,fps=30[v]"
    sh([FF, "-v", "error", "-y", "-ss", f"{s0:.3f}", "-t", f"{take:.3f}", "-i", src, "-filter_complex", vf, "-map", "[v]", "-an",
        "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", "-r", "30", out])
    return src, s0, slow, take


def render(wd, plan, preview):
    job = REMOTION / "jobs" / (wd.name.replace(" ", "_") + "-stage")
    if job.exists():
        shutil.rmtree(job)
    shutil.copytree(SKILL / "remotion" / "stage", job / "src")
    pub = job / "public"
    (pub / "fonts").mkdir(parents=True)
    for w in (400, 500, 700, 900):
        shutil.copy2(SKILL / "assets" / "fonts" / f"roboto-{w}.woff2", pub / "fonts")
    shutil.copy2(wd / "tight.mp4", pub / "tight.mp4")
    shutil.copy2(wd / "stage" / "tail.mp4", pub / "tail.mp4")
    if plan["behind"]:
        if not (wd / "subject.webm").exists():
            fail("stage.json uses 'behind' effects but $WD/subject.webm is missing: run cutout.py first (background, about 5 s per 1 s of video)")
        shutil.copy2(wd / "subject.webm", pub / "subject.webm")
    save(job / "src" / "plan.json", plan)
    out = wd / "stage" / ("picture_preview.mp4" if preview else "picture.mp4")
    cmd = [NODE, str(REMOTION / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"), "render", f"jobs/{job.name}/src/index.jsx", "StageReel", str(out),
           f"--public-dir=jobs/{job.name}/public", "--codec=h264", f"--crf={23 if preview else 16}", "--log=warn"]
    if preview:
        cmd.append("--scale=0.5")
    print("rendering the picture ...", flush=True)
    r = subprocess.run(cmd, cwd=str(REMOTION), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode or not out.exists():
        fail("remotion render failed:\n" + (r.stdout + r.stderr)[-900:])
    return out


def mix(wd, plan, hold, out_wav):
    """His voice (cleaned), the real room after the last word, 3 to 5 kit sounds ducked under the voice, fade, -14 LUFS."""
    total, vend, fade = plan["total_frames"] / FPS, plan["vend"], plan["fade_start"] / FPS
    tight = wd / "tight.mp4"
    src, s0_tail, _, take = hold
    words = load(wd / "tight_words.json")["words"]
    gaps = sorted([(words[i + 1]["start"] - words[i]["end"], words[i]["end"]) for i in range(len(words) - 1) if words[i]["start"] < vend], reverse=True)[:2]
    clean = "adeclick,highpass=f=90,afftdn=nr=10:nf=-38:tn=1"
    args = [FF, "-v", "error", "-y", "-i", tight, "-ss", f"{s0_tail + (vend - plan['tail']['from'] / FPS):.3f}", "-t", f"{max(0.1, min(0.7, take - 0.05)):.3f}", "-i", src]
    fc = [f"[0:a]aresample=48000,atrim=0:{vend},{clean},afade=t=in:d=0.06[va0]", f"[1:a]aresample=48000,{clean}[tl]",
          "[va0][tl]acrossfade=d=0.02:c1=tri:c2=tri[va]"]
    n_in = 2
    if gaps and gaps[0][0] > 0.2:
        rt = []
        for g, t in gaps:
            args += ["-ss", f"{t + 0.04:.3f}", "-t", f"{max(0.12, min(0.4, g - 0.08)):.3f}", "-i", tight]
            rt.append(f"[{n_in}:a]aresample=48000,{clean}[r{n_in}]"); n_in += 1
        fc += rt
        labels = "".join(f"[r{i}]" for i in range(2, n_in))
        fc.append(f"{labels}concat=n={n_in - 2}:v=0:a=1,aloop=loop=40:size=20000,atrim=0:{max(0.2, total - vend):.3f}[rt]")
    else:
        fc.append(f"anullsrc=r=48000:cl=mono,atrim=0:{max(0.2, total - vend):.3f}[rt]")
    fc += [f"[va][rt]acrossfade=d=0.04:c1=tri:c2=tri,aformat=channel_layouts=stereo,atrim=0:{total}[voice]", "[voice]asplit=2[vkey][vmix]"]
    sfx = plan["sfx"]
    if sfx:
        # no sidechain ducker and no gate. Each sound sits at its fixed kit level (8 to 16 dB under the voice) and
        # fades out on its own, so nothing can add a spike (the ducker made a click at 8.2 s on the stage kit test).
        lab = []
        for k, x in enumerate(sfx):
            f = SOUNDS / x["file"]
            args += ["-i", f]
            on = onset(f)
            kit = next(v for v in KIT.values() if v["file"] == x["file"])
            shift = peak_delay(f, on) if kit.get("align_peak") else 0.0  # a short hit's loudest point lands on the action
            ms = int(max(0.0, x["t"] - shift) * 1000)
            ln = kit.get("max_len", 1.0)
            # adelay's lead-in is dropped by amix (ffmpeg 9), so every sound played near 0 s. Real silence + concat is exact.
            fc.append(f"[{n_in}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,atrim=start={on}:duration={ln},asetpts=PTS-STARTPTS,"
                      f"afade=t=in:d=0.004,afade=t=out:st={ln * 0.75:.3f}:d={ln * 0.25:.3f},volume={x['gain_db']}dB[c{k}];"
                      f"anullsrc=r=48000:cl=stereo,atrim=0:{ms / 1000:.3f},aformat=sample_fmts=fltp[z{k}];[z{k}][c{k}]concat=n=2:v=0:a=1,apad=whole_dur={total}[s{k}]")
            lab.append(f"[s{k}]"); n_in += 1
        fc.append("".join(lab) + f"amix=inputs={len(sfx)}:normalize=0:duration=longest,atrim=0:{total}[sx]")
        fc.append("[vkey]anullsink")
        fc.append(f"[vmix][sx]amix=inputs=2:normalize=0:duration=first,afade=t=in:d=0.08,afade=t=out:st={fade}:d={total - fade}[fa]")
    else:
        fc.append(f"[vmix]afade=t=in:d=0.08,afade=t=out:st={fade}:d={total - fade}[fa]")
        fc.append("[vkey]anullsink")
    raw = wd / "stage" / "mix_raw.wav"
    sh(args + ["-filter_complex", ";".join(fc), "-map", "[fa]", "-t", str(total), raw])
    i0, _ = lufs(raw)
    sh([FF, "-v", "error", "-y", "-i", raw, "-af", f"volume={-14.0 - i0:.2f}dB,aresample=192000,alimiter=limit=0.8:level=0:attack=1:release=40,aresample=48000", "-ar", "48000", out_wav])
    spikes = find_spikes(out_wav, [x["t"] for x in plan["sfx"]])
    if spikes:
        # a click that is already in the speaker's own recording is not one the edit made: same voice, same level, same test
        ref = wd / "stage" / "voice_check.wav"
        sh([FF, "-v", "error", "-y", "-i", tight, "-vn", "-ac", "1", "-af", f"aresample=48000,atrim=0:{vend},{clean},volume={-14.0 - i0:.2f}dB", ref])
        own = find_spikes(ref, ratio_db=11, floor=0.2)
        mine = [t for t in spikes if not any(abs(t - o) <= 0.06 for o in own)]
        if len(mine) < len(spikes):
            print(f"WARNING: clicks already in the recording at {', '.join(f'{t:.2f} s' for t in spikes if t not in mine)} (left as filmed)")
        if mine:
            fail(f"audio spike (a click) at {', '.join(f'{t:.3f} s' for t in mine)}: render the stems one by one to find it ")


def storyboard(wd, plan, video, out):
    """One sheet: a still per shot (after its card settles), labelled with the shot number, layout and time."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(str(SKILL / "assets" / "fonts" / "roboto-700.ttf"), 22)
    tiles = []
    for k, s in enumerate(plan["shots"]):
        f = min(s["f0"] + 26, s["f1"] - 3)
        p = wd / "stage" / f"still_{k + 1:02d}.png"
        sh([FF, "-v", "error", "-y", "-ss", f"{f / FPS:.3f}", "-i", video, "-frames:v", "1", "-vf", "scale=360:640", p])
        im = Image.open(p).convert("RGB")
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 360, 44], fill=(0, 0, 0))
        card = (s.get("card") or {}).get("type", "")
        d.text((12, 10), f"{k + 1} {s['layout']} {s['f0'] / FPS:.1f}-{s['f1'] / FPS:.1f}s {card}", font=font, fill=(255, 255, 255))
        tiles.append(im)
    cols = min(4, len(tiles))
    rows = -(-len(tiles) // cols)
    sheet = Image.new("RGB", (cols * 360 + (cols - 1) * 8, rows * 640 + (rows - 1) * 8), (40, 40, 40))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % cols) * 368, (i // cols) * 648))
    sheet.save(out)


def main():
    wd = Path(sys.argv[1])
    preview = "--preview" in sys.argv
    if not preview and "--final" not in sys.argv:
        fail("say --preview or --final")
    plan, errors = build(wd)
    if errors:
        fail("the plan does not pass stage_plan.py:\n - " + "\n - ".join(errors))
    (wd / "stage").mkdir(exist_ok=True)
    save(wd / "stage" / "plan.json", plan)
    (wd / "stage" / "shots.md").write_text(table(plan), encoding="utf-8")
    hold = make_tail(wd, plan, wd / "stage" / "tail.mp4")
    slow = hold[2]
    pic = render(wd, plan, preview)
    wav = wd / "stage" / "mix.wav"
    mix(wd, plan, hold, wav)
    out = wd / "stage" / ("preview.mp4" if preview else "final.mp4")
    sh([FF, "-v", "error", "-y", "-i", pic, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-t", str(plan["total_frames"] / FPS), "-movflags", "+faststart", out])
    save(wd / "stage" / "sfx_used.json", {"sounds": plan["sfx"], "licence_url": "https://mixkit.co/license/#sfxFree"})
    info = probe(out)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    dur = float(info["format"]["duration"])
    i, tp = lufs(out)
    want_w = 540 if preview else 1080
    problems = []
    if int(v["width"]) != want_w: problems.append(f"width {v['width']} (want {want_w})")
    if abs(dur - plan["total_frames"] / FPS) > 0.1: problems.append(f"length {dur:.2f} s (want {plan['total_frames'] / FPS:.2f})")
    if abs(i + 14) > 1.0: problems.append(f"loudness {i:.1f} LUFS (want -14)")
    if tp > -1.0: problems.append(f"true peak {tp:.1f} dBTP (want -1.0 or lower)")
    if slow > 1.0: print(f"note: the hold after the last word plays at {1 / slow:.2f}x (the take was short)")
    if preview:
        storyboard(wd, plan, pic, wd / "stage" / "storyboard.png")
        lines = ["# Storyboard: what you approve", "", table(plan), ""]
        (wd / "stage" / "storyboard.md").write_text("\n".join(lines), encoding="utf-8")
    print(table(plan))
    if problems:
        fail("; ".join(problems))
    ok(f"{out} ({dur:.1f} s, {i:.1f} LUFS, {tp:.1f} dBTP){'; storyboard.png written' if preview else ''}")


if __name__ == "__main__":
    main()
