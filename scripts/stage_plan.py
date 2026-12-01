"""Stage kit, plan step . Turns the short $WD/stage.json you write into frame-exact timings
and checks the stage rules before anything renders.

Usage : python stage_plan.py "$WD"
Input : $WD/tight_words.json, $WD/tight.mp4, $WD/stage.json, optional $WD/intake.json (face), $WD/format.json
Output: $WD/stage/plan.json (read by remotion/stage), $WD/stage/shots.md (the shot table for the report)

stage.json (word numbers are the "i" in tight_words.json; run with --words to print them):
{
 "last_word": 52, optional: the last word kept in the reel (default: the last word)
 "em": [2, 5, 12], optional: caption words on the red pill (default: each card's trigger word)
 "allow_text": ["Stay posted"], optional: new on-screen text you OK'd (everything else must be his words)
 "captions": "pill", optional caption look: pill (default, ), box, karaoke, word (one big word at a time)
 "sounds": "none", optional: no kit sounds (for an A/B listen); default places 3 to 5
 "strict": false, optional: pacing rules (takeover share, change every 2.5 s) only warn; for one-effect demos
 "face": [550, 1118], optional: face centre in tight.mp4 (default: from intake.json)
 "shots": [
  {"layout": "CLOSE", "from": 0}, hook, full frame (scale 1.12 by default)
  {"layout": "STAGE", "from": 7, "card": {"type": "result", "title": "Result", "at": 10}},
  {"layout": "STAGE", "from": 13, "punch": true, "card": {"type": "switch", "label": "Doing the work myself", "at": 14, "strike": 18}},
  {"layout": "TAKEOVER", "from": 24, "card": {"type": "fanout", "from": "Team lead", "to": ["chat", "chat", "chat"], "token": "job", "at": [26, 28, 30]}},
  {"layout": "CLOSE", "from": 49, "push": true}
 ],
 "behind": [{"type": "typewall", "from": 0, "to": 6}, {"type": "clone", "at": [3, 5]}] CLOSE shots only, needs subject.webm
}

Cards ("at" and every other number below is a word number):
 result {title, at} waiting ring, red tick on the word
 switch {label, at, strike?, turn_on?} toggle flips (off by default), optional red strike on a word
 prompt {title, text, at, send?} his words type into a box, then the send button goes red
 checklist {title, items: [{text, at}]} each step ticks on its word
 fanout {from, to: [..], token, at: [..]} one thing hands a token to each node, one per word
 pick {title?, options: [..], open, at, pick, sized?} options appear on "open", a ring settles on option "pick" on "at"
 chips {items: [{text, at}]} a pill pops in for each thing he lists
 counter {to: "240", prefix?, suffix?, label?, at} the number he says rolls up digit by digit
 bigword {text, at, sub?, sub_at?} one word or number lands huge
 phones {at: [..], pick?, pick_at?, labels?} made-up phones side by side, one gets picked ; labels = his words on each screen
 flow {steps: [{text, at}]} A -> B -> C, each step on its word
 match {pairs: [{a, at, b, link_at}]} each thing goes with another: "a" lights on "at", a line draws to "b" on "link_at"
"""
import os as _os, subprocess as _sp, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode:  # Windows: rerun in UTF-8 mode (file text, printed symbols, tool output)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8", *_sys.argv]))
import json
import re
import sys
from pathlib import Path

from common import fail, load, ok, probe, save

FPS = 30
F = lambda t: int(round(t * FPS))
norm = lambda s: re.sub(r"[^a-z0-9']", "", s.lower().replace("’", "'"))
TRAVEL, ROLL = 9, 20


def tokens(s):
    return [norm(x) for x in re.split(r"[\s\-/]+", str(s)) if norm(x)]


def build(wd):
    wd = Path(wd)
    words = load(wd / "tight_words.json")["words"]
    spec = load(wd / "stage.json")
    L = spec.get("last_word", len(words) - 1)
    words = words[:L + 1]
    spoken = {norm(w["w"]) for w in words}
    allowed = spoken | {t for a in spec.get("allow_text", []) for t in tokens(a)}
    tight_dur = float(probe(wd / "tight.mp4")["format"]["duration"])
    errors = []

    face = spec.get("face")
    if not face and (wd / "intake.json").exists() and load(wd / "intake.json").get("face_box_median"):
        x, y, w, h = load(wd / "intake.json")["face_box_median"]
        face = [round((x + w / 2) * 1080), round((y + h / 2) * 1920)]
    face = face or [540, 800]

    # --- timeline ---
    vend = words[-1]["end"] + 0.05
    total = F(vend + 1.25)          # last word, about 1 s hold, then a soft fade
    fade_start = F(vend + 0.55)
    shots = spec["shots"]
    if shots[0]["from"] != 0 or shots[0]["layout"] != "CLOSE":
        errors.append("the first shot must be CLOSE from word 0 (the hook is his face)")
    if shots[-1]["layout"] != "CLOSE":
        errors.append("the last shot must be CLOSE (his last line on his face)")
    for k, s in enumerate(shots):
        if s["layout"] not in ("CLOSE", "STAGE", "TAKEOVER"):
            errors.append(f"shot {k + 1}: layout must be CLOSE, STAGE or TAKEOVER")
        if k and s["from"] <= shots[k - 1]["from"]:
            errors.append(f"shot {k + 1}: 'from' must be after the previous shot's")
        s["f0"] = 0 if k == 0 else F((words[s["from"] - 1]["end"] + words[s["from"]]["start"]) / 2)  # cut in the gap between words
    for k, s in enumerate(shots):
        s["f1"] = shots[k + 1]["f0"] if k + 1 < len(shots) else total
        s["to"] = shots[k + 1]["from"] - 1 if k + 1 < len(shots) else L
    close_n = 0
    for s in shots:
        if s["layout"] == "CLOSE":
            s.setdefault("scale", 1.12 if close_n % 2 == 0 else 1.0)
            close_n += 1

    W = lambda i: F(words[i]["start"])
    events, triggers = [], []

    def word_in(k, s, i, what):
        if not isinstance(i, int) or not (s["from"] <= i <= s["to"]):
            errors.append(f"shot {k + 1} ({s['layout']}): {what} = word {i}, but this shot covers words {s['from']} to {s['to']}")
            return False
        return True

    def text_ok(k, txt):
        bad = [t for t in tokens(txt) if t not in allowed and not t.isdigit()]
        if bad:
            errors.append(f"shot {k + 1}: on-screen text '{txt}' has words he did not say: {bad} ")

    def ev(f, kind, prio, what):
        events.append({"f": f, "kind": kind, "prio": prio, "what": what})

    for k, s in enumerate(shots):
        c = s.get("card")
        if s["layout"] in ("STAGE", "TAKEOVER") and not c:
            errors.append(f"shot {k + 1}: a {s['layout']} shot needs a card")
        if not c:
            continue
        t = c.get("type")
        c = dict(c)
        try:
            if t == "result":
                if word_in(k, s, c["at"], "at"): c["at"] = W(c["at"]); ev(c["at"], "click", 3, "tick lands"); triggers.append(c["at"])
                text_ok(k, c.get("title", "Result"))
            elif t == "switch":
                text_ok(k, c["label"])
                if word_in(k, s, c["at"], "at"): c["at"] = W(c["at"]); ev(c["at"], "click", 3, "switch flips"); triggers.append(c["at"])
                if c.get("strike") is not None and word_in(k, s, c["strike"], "strike"): c["strike"] = W(c["strike"]); ev(c["strike"], "marker", 2, "strike drawn")
            elif t == "prompt":
                text_ok(k, c["text"]); text_ok(k, c.get("title", "Claude"))
                if word_in(k, s, c["at"], "at"):
                    a = W(c["at"])
                    send = W(c["send"]) if c.get("send") is not None and word_in(k, s, c["send"], "send") else None
                    room = (send or s["f1"] - 10) - a
                    c["per_char"] = max(0.5, min(1.6, room / max(1, len(c["text"]))))
                    c["at"] = a
                    c["send_at"] = send or a + int(c["per_char"] * len(c["text"])) + 3
                    ev(c["send_at"], "click", 3, "prompt sent"); triggers.append(a)
            elif t == "checklist":
                text_ok(k, c.get("title", "Checklist"))
                items = []
                for j, it in enumerate(c["items"]):
                    text_ok(k, it["text"])
                    if word_in(k, s, it["at"], f"items[{j}].at"):
                        items.append({"text": it["text"], "at": W(it["at"])}); ev(W(it["at"]), "click" if j == 0 else "pop2", 2 if j == 0 else 1, f"tick {j + 1}")
                c["items"] = items; triggers += [i["at"] for i in items[:1]]
            elif t == "fanout":
                for x in [c["from"], c["token"], *c["to"]]: text_ok(k, x)
                ats = []
                for j, a in enumerate(c["at"]):
                    ats.append(W(a) if word_in(k, s, a, f"at[{j}]") else None)
                c["at"], c["travel"] = ats, TRAVEL
                ev(s["f0"] + 2, "pop", 2, f"'{c['from']}' pops in")
                for j, a in enumerate(ats):
                    if a is not None: ev(a + TRAVEL, "pop2", 1, f"token {j + 1} lands")
                triggers += [a for a in ats[:1] if a is not None]
            elif t == "pick":
                for x in c["options"] + ([c["title"]] if c.get("title") else []): text_ok(k, x)
                if word_in(k, s, c["open"], "open") and word_in(k, s, c["at"], "at"):
                    c["open"], c["at"] = W(c["open"]), W(c["at"])
                    if c["at"] < c["open"] + 27: errors.append(f"shot {k + 1}: pick needs about 1 s between 'open' and 'at' for the ring to scan")
                    ev(c["at"], "click", 3, "ring settles on the pick"); triggers.append(c["at"])
                c["pick"] = c.get("pick", 0)
                if not (0 <= c["pick"] < len(c["options"])): errors.append(f"shot {k + 1}: pick index out of range")
            elif t == "chips":
                items = []
                for j, it in enumerate(c["items"]):
                    text_ok(k, it["text"])
                    if word_in(k, s, it["at"], f"items[{j}].at"):
                        items.append({"text": it["text"], "at": W(it["at"])}); ev(W(it["at"]), "pop" if j == 0 else "pop2", 1, f"chip {j + 1}")
                c["items"] = items; triggers += [i["at"] for i in items[:1]]
            elif t == "counter":
                digits = re.sub(r"[^0-9]", "", str(c["to"]))
                if digits not in {re.sub(r"[^0-9]", "", w["w"]) for w in words} and str(c["to"]) not in spec.get("allow_text", []):
                    errors.append(f"shot {k + 1}: counter {c['to']} is not a number he says ")
                for x in (c.get("label"), c.get("suffix")):
                    if x: text_ok(k, x)
                if word_in(k, s, c["at"], "at"): c["at"] = W(c["at"]); c["roll"] = ROLL; ev(c["at"] + ROLL, "stamp", 3, "number lands"); triggers.append(c["at"])
            elif t == "bigword":
                text_ok(k, c["text"])
                if c.get("sub"): text_ok(k, c["sub"])
                if word_in(k, s, c["at"], "at"):
                    c["at"] = W(c["at"]); ev(c["at"], "stamp", 3, f"'{c['text']}' lands"); triggers.append(c["at"])
                    c["sub_at"] = W(c["sub_at"]) if c.get("sub_at") is not None and word_in(k, s, c["sub_at"], "sub_at") else c["at"] + 8
            elif t == "phones":
                for lb in c.get("labels", []):
                    text_ok(k, lb)
                ats = [W(a) for j, a in enumerate(c["at"]) if word_in(k, s, a, f"at[{j}]")]
                c["at"] = ats
                if ats: ev(ats[0], "paper", 1, "phones slide in")
                for j, a2 in enumerate(ats[1:]):  # each later phone is a change too (B test, 30 Nov)
                    ev(a2, "none", 0, f"phone {j + 2} slides in")
                if c.get("pick") is not None and word_in(k, s, c.get("pick_at"), "pick_at"):
                    c["pick_at"] = W(c["pick_at"]); ev(c["pick_at"], "click", 3, "a phone gets picked"); triggers.append(c["pick_at"])
            elif t == "flow":
                steps = []
                for j, st in enumerate(c["steps"]):
                    text_ok(k, st["text"])
                    if word_in(k, s, st["at"], f"steps[{j}].at"):
                        steps.append({"text": st["text"], "at": W(st["at"])})
                        ev(W(st["at"]), "click" if j == len(c["steps"]) - 1 else "pop", 2 if j == len(c["steps"]) - 1 else 1, f"step {j + 1}")
                c["steps"] = steps; triggers += [x["at"] for x in steps[-1:]]
            elif t == "broll":
                errors.append(f"shot {k + 1}: AI b-roll is not part of reel-kit; use a real clip or another card")
            elif t == "match":
                pairs = []
                for j, pr in enumerate(c["pairs"]):
                    text_ok(k, pr["a"]); text_ok(k, pr["b"])
                    if word_in(k, s, pr["at"], f"pairs[{j}].at") and word_in(k, s, pr["link_at"], f"pairs[{j}].link_at"):
                        pairs.append({"a": pr["a"], "b": pr["b"], "at": W(pr["at"]), "link_at": W(pr["link_at"])})
                        ev(W(pr["at"]), "pop" if j == 0 else "pop2", 2, f"'{pr['a']}' lights up"); ev(W(pr["link_at"]), "marker", 2, f"line to '{pr['b']}'")
                c["pairs"] = pairs; triggers += [x["at"] for x in pairs]
            else:
                errors.append(f"shot {k + 1}: unknown card type '{t}'")
        except KeyError as e:
            errors.append(f"shot {k + 1}: card '{t}' is missing {e}")
        s["card"] = c

    # --- handoff (FLIP): a single chip whose text is the next fanout's root becomes that root, no duplicate pill ---
    for k in range(len(shots) - 1):
        a, b = shots[k].get("card") or {}, shots[k + 1].get("card") or {}
        if a.get("type") == "chips" and len(a.get("items", [])) == 1 and b.get("type") == "fanout" and norm(a["items"][0]["text"]) == norm(b["from"]):
            shots[k]["handoff_out"] = True
            b["handoff_from"] = True
            sc = 1.1 if shots[k + 1]["layout"] == "TAKEOVER" else 1.0
            chip_y = 205 + 340  # chip centre in the frame (STAGE zone, one row)
            root_y = (880 - 340 * sc if sc > 1 else 205) + 110 * sc
            b["handoff_dy"] = round((chip_y - root_y) / sc)
            b["handoff_scale"] = round((72 / 50) / sc, 2)  # the single chip is drawn at size 72, the root at 50
            events[:] = [e for e in events if e["what"] != f"'{b['from']}' pops in"]

    # --- behind-him effects (CLOSE only) ---
    behind = []
    for b in spec.get("behind", []):
        i0 = b.get("from", min(b.get("at", [0])))
        host = next((s for s in shots if s["from"] <= i0 <= s["to"]), None)
        if not host or host["layout"] != "CLOSE":
            errors.append(f"behind {b['type']}: must sit inside a CLOSE shot"); continue
        if b["type"] == "typewall":
            ws = [{"w": re.sub(r"[^\w']", "", words[i]["w"]), "f": W(i)} for i in range(b["from"], b["to"] + 1) if len(norm(words[i]["w"])) > 2]
            behind.append({"type": "typewall", "f0": W(b["from"]), "f1": min(host["f1"], F(words[b["to"]]["end"] + 0.3)), "words": ws, "top": b.get("top", 300)})
        elif b["type"] == "clone":
            ats = [W(a) for a in b["at"]]
            behind.append({"type": "clone", "f0": ats[0], "f1": min(host["f1"], F(words[-1]["end"])), "at": ats})  # the cutout exists only for tight.mp4, not the hold
            for a in ats: ev(a, "pop", 2, "a clone pops in")
        else:
            errors.append(f"behind: unknown type {b['type']}")

    # --- checks ---
    cap = load(wd / "format.json").get("plate_share_cap", 0.4) if (wd / "format.json").exists() else 0.4
    take = sum(s["f1"] - s["f0"] for s in shots if s["layout"] == "TAKEOVER") / total
    # "strict": false (a one-effect demo or a quick test) turns the pacing rules below into warnings
    pace = errors if spec.get("strict", True) else []
    if not (0.25 <= take <= cap):
        pace.append(f"takeover share is {take:.0%}; wants 25% to {cap:.0%}")
    for k, s in enumerate(shots):
        if s["layout"] == "TAKEOVER" and s["f0"] < 45:
            pace.append(f"shot {k + 1}: no takeover in the first 1.5 s")
        if k and s["layout"] == "TAKEOVER" == shots[k - 1]["layout"] and (s["f1"] - shots[k - 1]["f0"]) > 120:
            pace.append(f"shots {k}-{k + 1}: two takeovers back to back for more than 4 s")
    changes = sorted({s["f0"] for s in shots} | {e["f"] for e in events} | {w["f"] for b in behind if b["type"] == "typewall" for w in b["words"]} | {F(vend)})
    for a, b in zip(changes, changes[1:]):
        if b - a > 75 and a < F(vend):
            pace.append(f"nothing changes from {a / FPS:.1f} s to {b / FPS:.1f} s ")

    if pace is not errors:
        for w in pace:
            print("WARNING (strict off):", w)

    # --- sounds: 3 to 5 real sounds on visible actions, >= 1 s apart, one file at most twice ---
    kit = load(Path(__file__).resolve().parent.parent / "assets" / "sfx" / "kit.json")["sounds"]
    chosen, used = [], {}
    for e in sorted(events, key=lambda e: (-e["prio"], e["f"])):
        if e["kind"] == "none" or spec.get("sounds") == "none" or len(chosen) >= 5 or e["f"] >= fade_start:
            continue
        if any(abs(e["f"] - c["f"]) < 30 for c in chosen) or used.get(e["kind"], 0) >= 2:
            continue
        chosen.append(e); used[e["kind"]] = used.get(e["kind"], 0) + 1
    chosen.sort(key=lambda e: e["f"])
    sfx = [{"file": kit[e["kind"]]["file"], "source_url": kit[e["kind"]]["source_url"], "licence": "Mixkit Sound Effects Free License",
            "t": round(e["f"] / FPS, 3), "gain_db": kit[e["kind"]]["gain_db"], "action": e["what"]} for e in chosen]

    # --- captions: one fixed row, 1 to 3 words, words build in as spoken ---
    em = set(spec["em"]) if "em" in spec else {min(range(len(words)), key=lambda i: abs(W(i) - f)) for f in triggers}
    starts = {s["from"] for s in shots}
    chunks, cur = [], []
    for i, w in enumerate(words):
        if cur and (len(cur) == 3 or i in starts or re.search(r"[.,?!;:]$", words[i - 1]["w"]) or w["start"] - words[i - 1]["end"] > 0.3):
            chunks.append(cur); cur = []
        cur.append(i)
    chunks.append(cur)
    caps = []
    for k, ch in enumerate(chunks):
        end = words[ch[-1]]["end"]
        nxt = words[chunks[k + 1][0]]["start"] if k + 1 < len(chunks) else None
        end = (nxt if nxt - end < 0.4 else end + 0.25) if nxt is not None else fade_start / FPS
        caps.append({"start": round(words[ch[0]]["start"] - 0.02, 3), "end": round(end, 3),
                     "words": [{"w": re.sub(r"[.,;:]$", "", words[i]["w"]), "start": words[i]["start"], "em": i in em} for i in ch]})

    plan = {"shots": shots, "behind": behind, "captions": caps, "caption_y": 1545, "face": face, "total_frames": total, "fade_start": fade_start,
            "tight_frames": F(tight_dur), "vend": round(vend, 3), "tail": {"from": F(words[-1]["end"]), "frames": total - F(words[-1]["end"])},
            "sfx": sfx, "takeover_share": round(take, 3), "caption_style": spec.get("captions", "pill")}
    return plan, errors


def table(plan):
    rows = ["| # | Time (s) | Layout | Card |", "|---|---|---|---|"]
    for k, s in enumerate(plan["shots"]):
        rows.append(f"| {k + 1} | {s['f0'] / FPS:.2f} to {s['f1'] / FPS:.2f} | {s['layout']}{' (punch)' if s.get('punch') else ''} | {(s.get('card') or {}).get('type', '-')} |")
    rows.append(f"\nTakeover share {plan['takeover_share']:.0%}. Sounds: " + ", ".join(f"{x['file'].split('_')[0]} at {x['t']:.2f} s ({x['action']})" for x in plan["sfx"]))
    return "\n".join(rows)


if __name__ == "__main__":
    wd = Path(sys.argv[1])
    if "--words" in sys.argv:
        for w in load(wd / "tight_words.json")["words"]:
            print(f"{w['i']:>3} {w['start']:6.2f} {w['w']}")
        sys.exit(0)
    plan, errors = build(wd)
    (wd / "stage").mkdir(exist_ok=True)
    save(wd / "stage" / "plan.json", plan)
    (wd / "stage" / "shots.md").write_text(table(plan), encoding="utf-8")
    print(table(plan))
    if errors:
        fail("\n - " + "\n - ".join(errors))
    if len(plan["sfx"]) < 3:
        print(f"WARNING: only {len(plan['sfx'])} sounds found a visible action; aims for 3 to 5")
    ok(f"{len(plan['shots'])} shots, {plan['total_frames'] / FPS:.1f} s, takeover {plan['takeover_share']:.0%}, {len(plan['sfx'])} sounds")
