// the speaker's stage format as a template. Everything comes from plan.json (written by scripts/stage_plan.py).
// Layouts per shot: CLOSE (the speaker full frame), STAGE (the speaker in a card in the bottom half, a card acts out the line above him),
// TAKEOVER (the speaker slides away, his voice goes on, the card plays big). Picture only: stage_build.py mixes the audio.
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, OffthreadVideo, Freeze, staticFile, useCurrentFrame, interpolate, delayRender, continueRender} from 'remotion';
import plan from './plan.json';
import {CARDS, BrollMedia, C, clamp, sp, ease, FPS} from './cards';

const useFonts = () => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all([400, 500, 700, 900].map((w) => new FontFace('Roboto', `url(${staticFile(`fonts/roboto-${w}.woff2`)})`, {weight: String(w)}).load()))
      .then((fs) => { fs.forEach((f) => document.fonts.add(f)); continueRender(h); })
      .catch(() => continueRender(h));
  }, [h]);
};

// ---------- camera: where the speaker's video sits for each layout ----------
const [FX, FY] = plan.face; // face centre in the tight video
const cardAy = Math.max(0, Math.min(755, FY - 395));
const ST = {
  CLOSE: (s) => ({x: 0, y: 0, w: 1080, h: 1920, r: 0, s, ax: FX, ay: FY, px: FX, py: FY}),
  STAGE: (punch) => ({x: 81, y: 930, w: 918, h: 1040, r: 44, s: punch ? 0.952 : 0.85, ax: 540, ay: punch ? Math.min(755, cardAy + 45) : cardAy, px: 540, py: 930}),
  TAKEOVER: () => ({x: 81, y: 2060, w: 918, h: 1040, r: 44, s: 0.85, ax: 540, ay: cardAy, px: 540, py: 2060}),
};
const lerp = (a, b, p) => Object.fromEntries(Object.keys(a).map((k) => [k, a[k] + (b[k] - a[k]) * p]));
const shotAt = (frame) => { let k = 0; plan.shots.forEach((s, i) => { if (frame >= s.f0) k = i; }); return k; };
const restState = (s) => (s.layout === 'CLOSE' ? ST.CLOSE(s.scale) : s.layout === 'STAGE' ? ST.STAGE(s.punch) : ST.TAKEOVER());
const camera = (frame) => {
  const k = shotAt(frame), s = plan.shots[k];
  let cur = restState(s);
  if (s.layout === 'CLOSE' && s.push) cur = {...cur, s: s.scale + interpolate(frame, [s.f0, s.f1], [0, 0.06], clamp)};
  if (k === 0) return cur;
  const prev = restState(plan.shots[k - 1]);
  const a = plan.shots[k - 1].layout, b = s.layout;
  if (a === b) return cur; // jump cut inside one layout: an instant step (zoom or punch), never a slide
  if (a === 'TAKEOVER' && b === 'CLOSE') return cur; // hard cut back to his face, like the approved reel
  // springs capped at 1: an overshoot pushes the clip rectangle past the frame edge and the entrance seems to restart 
  const p = b === 'TAKEOVER' ? ease(frame, s.f0, 9) : Math.min(1, sp(frame, s.f0, {damping: 18, stiffness: 160, mass: 0.8}));
  return lerp(prev, cur, p);
};

const Video = () => {
  const frame = useCurrentFrame();
  const c = camera(frame);
  if (c.y >= 1920) return null;
  const tx = c.px - c.ax * c.s, ty = c.py - c.ay * c.s;
  const right = 1080 - (c.x + c.w), bottom = 1920 - (c.y + c.h);
  const inTail = plan.tail && frame >= plan.tail.from;
  const vf = inTail ? Math.min(frame - plan.tail.from, plan.tail.frames - 1) : Math.min(frame, plan.tight_frames - 1);
  return (
    <AbsoluteFill style={{clipPath: `inset(${c.y}px ${right}px ${bottom}px ${c.x}px round ${c.r}px)`}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transformOrigin: '0 0', transform: `translate(${tx}px, ${ty}px) scale(${c.s})`}}>
        <Freeze frame={vf}>
          <OffthreadVideo src={staticFile(inTail ? 'tail.mp4' : 'tight.mp4')} muted style={{width: 1080, height: 1920}} />
        </Freeze>
        <Behind frame={frame} />
      </div>
    </AbsoluteFill>
  );
};

// ---------- behind-him effects (CLOSE shots only; need subject.webm from cutout.py) ----------
const Subject = ({frame, style}) => (
  <Freeze frame={Math.min(frame, plan.tight_frames - 1)}>
    <OffthreadVideo src={staticFile('subject.webm')} muted transparent style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, ...style}} />
  </Freeze>
);
const TypeWall = ({frame, b}) => {
  const word = [...b.words].reverse().find((w) => frame >= w.f) || b.words[0];
  const rows = 6, rowH = 168;
  const op = ease(frame, b.f0, 5) * (1 - ease(frame, b.f1 - 4, 4));
  return (
    <div style={{position: 'absolute', inset: 0, opacity: op}}>
      <div style={{position: 'absolute', inset: 0, background: 'rgba(14,14,14,0.86)'}} />
      {Array.from({length: rows}).map((_, r) => {
        const live = r === 2 || r === 3;
        const text = (word.w.toUpperCase() + ' ').repeat(14);
        const dir = r % 2 ? -1 : 1;
        const x = -1400 + ((r * 233) % 500) + dir * (frame - b.f0) * 5; // long rows drift steadily, no wrap-around seam
        return (
          <div key={r} style={{position: 'absolute', left: x, top: b.top + r * rowH, whiteSpace: 'nowrap', fontFamily: 'Roboto', fontWeight: 900, fontSize: 150, letterSpacing: -2, lineHeight: 1,
            color: live ? (r === 2 ? C.white : C.red) : 'transparent', WebkitTextStroke: live ? '0' : '3px rgba(255,255,255,0.28)'}}>{text}</div>
        );
      })}
      <Subject frame={frame} />
    </div>
  );
};
const Clone = ({frame, b}) => (
  <div style={{position: 'absolute', inset: 0}}>
    {b.at.map((f, i) => {
      if (frame < f || frame >= b.f1) return null;
      const p = sp(frame, f, {damping: 12, stiffness: 200, mass: 0.7});
      const side = i % 2 === 0 ? -1 : 1;
      const out = ease(frame, b.f1 - 9, 9); // soft exit: the clones slide back into him and fade, never vanish in one frame (review 30 Nov)
      return <Subject key={i} frame={frame} style={{transformOrigin: '50% 100%', transform: `translateX(${side * 330 * p * (1 - out)}px) scale(${0.82})`, opacity: 0.92 * Math.min(1, p * 2) * (1 - out), filter: 'brightness(0.8)'}} />;
    })}
    {b.at.some((f) => frame >= f) && frame < b.f1 && <Subject frame={frame} />}
  </div>
);
const Behind = ({frame}) => {
  const b = (plan.behind || []).find((x) => frame >= x.f0 && frame < x.f1);
  if (!b) return null;
  return b.type === 'typewall' ? <TypeWall frame={frame} b={b} /> : b.type === 'clone' ? <Clone frame={frame} b={b} /> : null;
};

// ---------- the card for each STAGE / TAKEOVER shot ----------
const CardZone = ({frame, s, next}) => {
  // The next card comes in 4 frames before the cut. Across a layout change the old card stays up until the new card's
  // parts are in (f1 + 6): never an empty frame. In the same zone (STAGE to STAGE) it leaves fast so two cards never
  // sit on top of each other. A handoff card (its text becomes the next card's first element) leaves on the cut.
  const exitAt = s.handoff_out ? s.f1 - 4 : next && next.layout === s.layout ? s.f1 - 3 : s.f1 + 6;
  const exitLen = s.handoff_out ? 1 : 5;
  if (!s.card || frame < s.f0 - 4 || frame >= exitAt + exitLen) return null;
  const Card = CARDS[s.card.type];
  if (!Card) return null;
  const f0 = s.f0 + 2;
  if (s.card.type === 'broll' && s.layout === 'TAKEOVER') { // full-frame AI clip under his voice
    const op = ease(frame, s.f0 - 3, 5) * (1 - ease(frame, exitAt, exitLen));
    return <AbsoluteFill style={{opacity: op}}><BrollMedia c={s.card} f0={s.f0 - 3} /></AbsoluteFill>;
  }
  // a handoff root starts exactly where the chip was: no extra entrance move on top of the glide
  const p = s.card.handoff_from ? 1 : sp(frame, s.f0 - 4, {damping: 15, stiffness: 220, mass: 0.6});
  const e = ease(frame, exitAt, exitLen);
  const big = s.layout === 'TAKEOVER';
  const sc = big ? 1.1 : 1;
  const left = big ? 540 - 480 * sc : 60, top = big ? 880 - 340 * sc : 205;
  return (
    <div style={{position: 'absolute', left, top, width: 960, height: 680, transformOrigin: '0 0', transform: `scale(${sc})`}}>
      <div style={{position: 'absolute', inset: 0, opacity: Math.min(1, p * 2.2) * (1 - e), transform: `translateY(${(1 - p) * 50 - e * 40}px) scale(${0.94 + 0.06 * p})`, transformOrigin: '50% 50%'}}>
        <Card frame={frame} c={s.card} f0={f0} s0={s.f0 - 4} />
      </div>
    </div>
  );
};

// ---------- captions: one fixed row , words build in as spoken, emphasis on the red pill ----------
const Captions = ({frame}) => {
  const t = frame / FPS;
  const chunk = plan.captions.find((c) => t >= c.start && t < c.end);
  if (!chunk) return null;
  const style = plan.caption_style || 'pill';
  if (style !== 'pill') return <CaptionAlt frame={frame} chunk={chunk} style={style} />;
  return (
    <div style={{position: 'absolute', left: 30, right: 30, top: plan.caption_y - 45, height: 90, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 14}}>
      {chunk.words.filter((w) => t >= w.start - 0.02).map((w, i) => (
        <span key={i} style={{fontFamily: 'Roboto', fontWeight: 700, fontSize: 54, color: C.white, letterSpacing: -0.3, whiteSpace: 'nowrap', padding: w.em ? '4px 18px 6px' : '4px 0', borderRadius: 14, background: w.em ? C.red : 'transparent', textShadow: w.em ? 'none' : '0 2px 10px rgba(0,0,0,0.75), 0 0 2px rgba(0,0,0,0.9)'}}>{w.w}</span>
      ))}
    </div>
  );
};

// Other caption looks for when the speaker wants a change (pill stays the default, ). Same fixed row, same words.
const CaptionAlt = ({frame, chunk, style}) => {
  const t = frame / FPS;
  const base = {fontFamily: 'Roboto', whiteSpace: 'nowrap', letterSpacing: -0.3};
  if (style === 'word') { // one word at a time, big, pops on its word
    const w = [...chunk.words].reverse().find((x) => t >= x.start - 0.02);
    if (!w) return null;
    const p = sp(frame, Math.round((w.start - 0.02) * FPS), {damping: 12, stiffness: 300, mass: 0.5});
    return (
      <div style={{position: 'absolute', left: 0, right: 0, top: plan.caption_y - 80, height: 160, display: 'flex', justifyContent: 'center', alignItems: 'center'}}>
        <span style={{...base, fontWeight: 900, fontSize: 104, textTransform: 'uppercase', color: w.em ? C.red : C.white, transform: `scale(${0.7 + 0.3 * p})`,
          textShadow: '0 4px 18px rgba(0,0,0,0.8), 0 0 3px rgba(0,0,0,0.9)'}}>{w.w}</span>
      </div>
    );
  }
  if (style === 'karaoke') { // the whole line shows at once, each word lights up as he says it
    return (
      <div style={{position: 'absolute', left: 30, right: 30, top: plan.caption_y - 45, height: 90, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 16}}>
        {chunk.words.map((w, i) => {
          const on = t >= w.start - 0.02;
          return <span key={i} style={{...base, fontWeight: 900, fontSize: 60, textTransform: 'uppercase', color: on ? (w.em ? C.red : C.white) : 'rgba(255,255,255,0.38)',
            textShadow: '0 3px 12px rgba(0,0,0,0.8)'}}>{w.w}</span>;
        })}
      </div>
    );
  }
  // box: white words on one black box, the word he is saying in red
  const shown = chunk.words.filter((w) => t >= w.start - 0.02);
  const cur = shown.length - 1;
  return (
    <div style={{position: 'absolute', left: 30, right: 30, top: plan.caption_y - 48, height: 96, display: 'flex', justifyContent: 'center', alignItems: 'center'}}>
      <div style={{display: 'flex', gap: 14, background: 'rgba(0,0,0,0.88)', borderRadius: 18, padding: '10px 26px 14px'}}>
        {shown.map((w, i) => <span key={i} style={{...base, fontWeight: 700, fontSize: 54, color: i === cur ? C.red : C.white}}>{w.w}</span>)}
      </div>
    </div>
  );
};

const Grid = () => (
  <AbsoluteFill style={{background: C.ink, backgroundImage: 'radial-gradient(rgba(255,255,255,0.13) 2.2px, transparent 2.6px)', backgroundSize: '40px 40px', backgroundPosition: '20px 20px'}} />
);

export const StageReel = () => {
  useFonts();
  const frame = useCurrentFrame();
  const fade = interpolate(frame, [plan.fade_start, plan.total_frames - 1], [1, 0], clamp);
  return (
    <AbsoluteFill style={{background: C.ink}}>
      <AbsoluteFill style={{opacity: fade}}>
        <Grid />
        {plan.shots.map((s, i) => <CardZone key={i} frame={frame} s={s} next={plan.shots[i + 1]} />)}
        <Video />
        <Captions frame={frame} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
