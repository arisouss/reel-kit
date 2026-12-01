"""Carousel from a reel: his own spoken lines become 1080x1350 slides with a still of him from that moment ().

Usage : python video_carousel.py "$WD" [out_folder] [--max 8]
Input : $WD/tight_words.json, $WD/tight.mp4, optional $WD/stage.json (last_word, em = the red words)
Output: slide_01.png ... (1080x1350, Instagram 4:5) + carousel_sheet.jpg (all slides on one sheet for your OK)
Cover = his first line up to the first pause (at most 8 words) on a full photo of him. Then one slide per sentence
(long sentences split at commas), the last slide is his payoff line. Only his words ; no CTA slide unless the speaker
gives the words. His look: ink black, white, red (#FF3B2F), Roboto. For copy help or a different shape, use ig-carousel.
"""
import os as _os, subprocess as _sp, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode:  # Windows: rerun in UTF-8 mode (file text, printed symbols, tool output)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8", *_sys.argv]))
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from common import FFMPEG

SKILL = Path(__file__).resolve().parent.parent
FONT = lambda w, s: ImageFont.truetype(str(SKILL / "assets" / "fonts" / f"roboto-{w}.ttf"), s)
norm = lambda x: re.sub(r"[^a-z']", "", x.lower())
INK, WHITE, RED, MUTED = (14, 14, 14), (255, 255, 255), (255, 59, 47), (154, 154, 165)
W, H = 1080, 1350


def frame_at(video, t, out):
    subprocess.run([str(FFMPEG), "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", str(out)], check=True)
    return Image.open(out).convert("RGB")


def wrap(d, words, font, width):
    lines, cur = [], []
    for w in words:
        test = " ".join(x[0] for x in cur + [w])
        if cur and d.textlength(test, font=font) > width:
            lines.append(cur); cur = []
        cur.append(w)
    lines.append(cur)
    return lines


def draw_words(d, lines, font, x, y, lh):
    for ln in lines:
        cx = x
        for w, em in ln:
            d.text((cx, y), w, font=font, fill=RED if em else WHITE)
            cx += d.textlength(w + " ", font=font)
        y += lh
    return y


def grid(im):
    d = ImageDraw.Draw(im)
    for gx in range(20, W, 40):
        for gy in range(20, H, 40):
            d.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=(46, 46, 46))


def main():
    wd = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else wd / "carousel"
    mx = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 8
    out.mkdir(parents=True, exist_ok=True)
    words = json.loads((wd / "tight_words.json").read_text())["words"]
    spec = json.loads((wd / "stage.json").read_text()) if (wd / "stage.json").exists() else {}
    words = words[:spec.get("last_word", len(words) - 1) + 1]
    em = set(spec.get("em", []))
    video = wd / "tight.mp4"
    fy = 0.58  # face centre as a share of the frame height (intake.json when there is one)
    if (wd / "intake.json").exists() and json.loads((wd / "intake.json").read_text()).get("face_box_median"):
        _, by, _, bh = json.loads((wd / "intake.json").read_text())["face_box_median"]
        fy = by + bh / 2
    # cover line: up to the first pause, at most 8 words
    n = 1
    while n < min(8, len(words)) and words[n]["start"] - words[n - 1]["end"] < 0.25 and not re.search(r"[.!?,]$", words[n - 1]["w"]):
        n += 1
    while n > 2 and norm(words[n - 1]["w"]) in ("and", "but", "so", "or", "the", "a"):
        n -= 1
    groups = [list(range(0, n))]
    cur = []
    for i in range(n, len(words)):
        cur.append(i)
        w = words[i]["w"]
        if re.search(r"[.!?]$", w) or (re.search(r",$", w) and len(cur) >= 5) or len(cur) >= 16:
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    while len(groups) > mx:  # keep the cover and the payoff; join the shortest neighbouring pair in the middle
        k = min(range(1, len(groups) - 2), key=lambda j: len(groups[j]) + len(groups[j + 1]))
        groups[k:k + 2] = [groups[k] + groups[k + 1]]
    tmp = out / "_frame.png"
    files = []
    for k, g in enumerate(groups):
        ws = [(re.sub(r"[.,;:]$", "", words[i]["w"]), i in em) for i in g]
        if k and len(ws) > 3 and norm(ws[0][0]) in ("and", "but", "so"):  # a slide never starts on "and"
            ws = ws[1:]
        ws[0] = (ws[0][0][:1].upper() + ws[0][0][1:], ws[0][1])
        t = (words[g[0]]["start"] + words[g[-1]]["end"]) / 2
        ph = frame_at(video, t, tmp)
        im = Image.new("RGB", (W, H), INK)
        d = ImageDraw.Draw(im)
        if k == 0:  # cover: full photo, dark fade at the bottom, big line
            fw = ph.resize((W, int(ph.height * W / ph.width)))
            top = int(max(0, min(fw.height - H, fy * fw.height - 0.36 * H)))  # his face sits in the upper third, clear of the line
            im.paste(fw.crop((0, top, W, top + H)), (0, 0))
            fade = Image.linear_gradient("L").resize((W, 700))
            im.paste(Image.new("RGB", (W, 700), INK), (0, H - 700), fade)
            d = ImageDraw.Draw(im)
            f = FONT(900, 104)
            lines = wrap(d, [(w.upper(), e) for w, e in ws], f, W - 140)
            y = H - 90 - len(lines) * 112
            draw_words(d, lines, f, 70, y, 112)
            d.rounded_rectangle([70, y - 58, 70 + 140, y - 20], 19, fill=RED)
            d.text((88, y - 55), "SWIPE", font=FONT(900, 28), fill=WHITE)
        else:
            grid(im)
            d.text((70, 70), f"{k + 1:02d}", font=FONT(900, 44), fill=RED)
            f = FONT(900, 92 if len(ws) <= 9 else 74)
            lh = 106 if len(ws) <= 9 else 88
            lines = wrap(d, ws, f, W - 140)
            draw_words(d, lines, f, 70, 170, lh)
            # a rounded still of him from that moment, bottom right
            cw, chh = 520, 640
            sc = max(cw / ph.width, chh / ph.height) * 1.5
            p2 = ph.resize((int(ph.width * sc), int(ph.height * sc)))
            left = (p2.width - cw) // 2
            ct = int(max(0, min(p2.height - chh, fy * p2.height - 0.42 * chh)))
            card = p2.crop((left, ct, left + cw, ct + chh))
            mask = Image.new("L", (cw, chh), 0)
            ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw, chh], 40, fill=255)
            sh = Image.new("RGBA", (cw + 80, chh + 80), (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle([40, 50, cw + 40, chh + 50], 40, fill=(0, 0, 0, 170))
            sh = sh.filter(ImageFilter.GaussianBlur(18))
            im.paste(sh, (W - cw - 70 - 40, H - chh - 70 - 40), sh)
            im.paste(card, (W - cw - 70, H - chh - 70), mask)
        p = out / f"slide_{k + 1:02d}.png"
        im.save(p)
        files.append(p)
    tmp.unlink(missing_ok=True)
    th = [Image.open(p).resize((270, 338)) for p in files]
    sheet = Image.new("RGB", (len(th) * 278 - 8, 338), (40, 40, 40))
    for i, t in enumerate(th):
        sheet.paste(t, (i * 278, 0))
    sheet.save(out / "carousel_sheet.jpg", quality=90)
    print(f"CHECK PASSED: {len(files)} slides in {out}")


if __name__ == "__main__":
    main()
