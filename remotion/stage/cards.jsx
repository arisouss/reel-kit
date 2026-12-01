// Stage kit cards . Each card draws inside a 960 x 680 box.
// STAGE puts the box above the speaker (top half); TAKEOVER puts it bigger in the middle of the frame.
// Every time value is a frame already worked out by stage_plan.py (word starts), so the JSX only draws.
import React from 'react';
import {interpolate, spring, Easing, OffthreadVideo, Sequence, staticFile} from 'remotion';
import plan from './plan.json';

export const FPS = 30;
// colours: the house look, or the work folder's brand.json (ink, red = the accent, white, muted) passed in by stage_build
export const C = {ink: '#0E0E0E', red: '#FF3B2F', white: '#FFFFFF', muted: '#9A9AA5', line: '#E4E4E8', surf: '#F4F4F6', grey: '#D6D6DC', ...(plan.colors || {})};
export const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'};
export const sp = (frame, f0, cfg = {damping: 16, stiffness: 170, mass: 0.7}) => (frame < f0 ? 0 : spring({frame: frame - f0, fps: FPS, config: cfg}));
export const bounce = (frame, f0) => sp(frame, f0, {damping: 10, stiffness: 220, mass: 0.6});
export const ease = (frame, f0, dur) => interpolate(frame, [f0, f0 + dur], [0, 1], {...clamp, easing: Easing.bezier(0.22, 1, 0.36, 1)});
const SH = '0 24px 60px rgba(0,0,0,0.45)';
const font = (w, s, c = C.ink) => ({fontFamily: 'Roboto', fontWeight: w, fontSize: s, color: c, letterSpacing: -0.4, lineHeight: 1.15});
const center = {display: 'flex', alignItems: 'center', justifyContent: 'center'};

// ---------- small parts ----------
const Dots = () => (
  <div style={{display: 'flex', gap: 12}}>
    {[0, 1, 2].map((i) => <div key={i} style={{width: 18, height: 18, borderRadius: 9, background: i === 0 ? C.red : C.grey}} />)}
  </div>
);
export const Window = ({x, y, w, h, title, children}) => (
  <div style={{position: 'absolute', left: x, top: y, width: w, height: h, background: C.white, borderRadius: 32, boxShadow: SH, overflow: 'hidden'}}>
    <div style={{height: 78, display: 'flex', alignItems: 'center', gap: 22, padding: '0 30px', borderBottom: `2px solid ${C.line}`}}>
      <Dots />
      <div style={font(700, 36)}>{title}</div>
    </div>
    <div style={{position: 'relative', padding: 34}}>{children}</div>
  </div>
);
const Check = ({size, prog, color = C.white}) => (
  <svg width={size} height={size} viewBox="0 0 100 100"><path d="M26 52 L44 70 L76 34" fill="none" stroke={color} strokeWidth={11} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={80} strokeDashoffset={80 * (1 - prog)} /></svg>
);
const TypingDots = ({frame, color = C.muted}) => (
  <div style={{display: 'flex', gap: 10}}>
    {[0, 1, 2].map((i) => <div key={i} style={{width: 16, height: 16, borderRadius: 8, background: color, opacity: 0.35 + 0.65 * Math.max(0, Math.sin(frame / 4 - i * 0.9))}} />)}
  </div>
);
const Pill = ({text, red, size = 48, style}) => (
  <div style={{...center, height: size * 2.1, padding: `0 ${size * 0.75}px`, borderRadius: size * 1.05, background: red ? C.red : C.white, boxShadow: SH, whiteSpace: 'nowrap', ...font(900, size, red ? C.white : C.ink), ...style}}>{text}</div>
);
const bez = (a, c, b, t) => [(1 - t) * (1 - t) * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0], (1 - t) * (1 - t) * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1]];

// ---------- 1. result: a waiting ring, then a red tick on the word ----------
const Result = ({frame, c}) => {
  const pc = bounce(frame, c.at);
  return (
    <Window x={130} y={60} w={700} h={560} title={c.title || 'Result'}>
      <div style={{position: 'relative', height: 410, ...center}}>
        {frame < c.at + 4 && (
          <svg width={300} height={300} style={{position: 'absolute', transform: `rotate(${frame * 4}deg)`, opacity: frame >= c.at ? 1 - (frame - c.at) / 4 : 1}}>
            <circle cx={150} cy={150} r={118} stroke="#CFCFD6" strokeWidth={14} fill="none" strokeDasharray="34 24" strokeLinecap="round" />
          </svg>
        )}
        {frame >= c.at && (
          <div style={{width: 250, height: 250, borderRadius: 125, background: C.red, ...center, transform: `scale(${pc})`, boxShadow: '0 14px 36px rgba(255,59,47,0.35)'}}>
            <Check size={200} prog={ease(frame, c.at + 2, 8)} />
          </div>
        )}
      </div>
    </Window>
  );
};

// ---------- 2. switch: a labelled toggle flips on the word, optional strike ----------
const Switch = ({frame, c}) => {
  const p = ease(frame, c.at, 6);
  const on = c.turn_on ? p : 1 - p; // 1 = on (red)
  const strike = c.strike != null ? ease(frame, c.strike, 9) : 0;
  return (
    <div style={{position: 'absolute', left: 40, top: 215, width: 880, height: 250, background: C.white, borderRadius: 36, boxShadow: SH, display: 'flex', alignItems: 'center', padding: '0 46px', justifyContent: 'space-between', boxSizing: 'border-box'}}>
      <div style={{position: 'relative', ...font(700, c.label.length > 22 ? 44 : 50, on < 0.5 && !c.turn_on ? C.muted : C.ink), maxWidth: 560}}>
        {c.label}
        <div style={{position: 'absolute', left: -6, top: '52%', height: 7, borderRadius: 4, background: C.red, width: `${strike * 104}%`}} />
      </div>
      <div style={{width: 170, height: 96, borderRadius: 48, background: on > 0.5 ? C.red : C.grey, position: 'relative', flexShrink: 0}}>
        <div style={{position: 'absolute', top: 8, left: 8 + on * 74, width: 80, height: 80, borderRadius: 40, background: C.white, boxShadow: '0 4px 10px rgba(0,0,0,0.25)'}} />
      </div>
    </div>
  );
};

// ---------- 3. prompt: what he tells the AI types itself into a box, then sends ----------
const Prompt = ({frame, c}) => {
  const n = Math.max(0, Math.min(c.text.length, Math.floor((frame - c.at) / c.per_char) + 1));
  const done = n >= c.text.length;
  const sendF = c.send_at;
  const sent = frame >= sendF;
  const caret = !done && Math.floor(frame / 8) % 2 === 0;
  return (
    <Window x={40} y={110} w={880} h={460} title={c.title || 'Claude'}>
      <div style={{position: 'relative', height: 300, borderRadius: 24, border: `3px solid ${sent ? C.red : C.line}`, background: C.surf, padding: 28, boxSizing: 'border-box'}}>
        <div style={font(500, c.text.length > 70 ? 38 : 46)}>
          {frame >= c.at ? c.text.slice(0, n) : ''}
          {caret && <span style={{display: 'inline-block', width: 4, height: 46, marginLeft: 4, background: C.red, verticalAlign: 'middle'}} />}
        </div>
        <div style={{position: 'absolute', right: 22, bottom: 22, width: 76, height: 76, borderRadius: 38, background: done ? C.red : C.grey, ...center, transform: `scale(${1 + 0.15 * Math.sin(Math.min(1, Math.max(0, frame - sendF) / 6) * Math.PI)})`}}>
          <svg width={40} height={40} viewBox="0 0 40 40"><path d="M20 32 V8 M9 18 L20 7 L31 18" stroke={C.white} strokeWidth={5} fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
        </div>
      </div>
    </Window>
  );
};

// ---------- 4. checklist: steps tick off as he says them ----------
const Checklist = ({frame, c}) => {
  const rowH = c.items.length > 3 ? 92 : 112;
  return (
    <Window x={90} y={40} w={780} h={110 + c.items.length * rowH + 30} title={c.title || 'Checklist'}>
      {c.items.map((it, i) => {
        const d = frame >= it.at;
        const p = bounce(frame, it.at);
        return (
          <div key={i} style={{display: 'flex', alignItems: 'center', gap: 28, height: rowH}}>
            <div style={{width: 64, height: 64, borderRadius: 32, flexShrink: 0, boxSizing: 'border-box', border: d ? 'none' : `5px solid ${C.grey}`, background: d ? C.red : 'transparent', ...center, transform: `scale(${d ? 0.8 + 0.2 * p : 1})`}}>
              {d && <Check size={56} prog={ease(frame, it.at + 1, 7)} />}
            </div>
            <div style={font(700, 46, d ? C.ink : C.muted)}>{it.text}</div>
          </div>
        );
      })}
    </Window>
  );
};

// ---------- 5. fanout: one thing hands jobs to several (tokens travel along curves) ----------
const Fanout = ({frame, c, f0}) => {
  const N = c.to.length;
  const xs = c.to.map((_, i) => (N === 1 ? 480 : 140 + (680 * i) / (N - 1)));
  const top = [480, 110], ny = 520, nw = N > 3 ? 200 : 250, nh = 200;
  const pTop = c.handoff_from ? 1 : bounce(frame, f0);
  const glide = c.handoff_from ? 1 - ease(frame, f0 - 6, 10) : 0; // FLIP: start at the chip's place, move to the root
  return (
    <div style={{position: 'absolute', inset: 0}}>
      <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width={960} height={680}>
        {xs.map((x, i) => {
          const d = ease(frame, f0 + 3 + i * 2, 12);
          return <path key={i} d={`M${top[0]} ${top[1] + 60} Q ${x} ${top[1] + 260} ${x} ${ny - nh / 2}`} stroke="#5A5A62" strokeWidth={6} fill="none" strokeLinecap="round" pathLength={100} strokeDasharray="100" strokeDashoffset={100 * (1 - d)} />;
        })}
      </svg>
      <div style={{position: 'absolute', left: top[0] - 300, width: 600, top: top[1] - 60, ...center, transform: `translateY(${glide * (c.handoff_dy || 0)}px) scale(${(0.6 + 0.4 * pTop) * (1 + glide * ((c.handoff_scale || 1) - 1))})`, opacity: Math.min(1, pTop * 2)}}>
        <Pill text={c.from} red size={50} />
      </div>
      {xs.map((x, i) => {
        const p = sp(frame, f0 + 4 + i * 3);
        const land = c.at[i] != null ? c.at[i] + c.travel : 1e9;
        const hit = frame >= land ? Math.max(0, 1 - (frame - land) / 10) : 0;
        const busy = frame >= land;
        return (
          <div key={i} style={{position: 'absolute', left: x - nw / 2, top: ny - nh / 2, width: nw, height: nh, borderRadius: 34, background: C.white, boxSizing: 'border-box', border: `6px solid ${hit > 0 ? C.red : C.white}`, opacity: Math.min(1, p * 1.5), transform: `translateY(${(1 - p) * 90}px) scale(${1 + 0.06 * hit})`, boxShadow: SH, display: 'flex', flexDirection: 'column', alignItems: 'center', paddingTop: 26}}>
            <div style={font(700, c.to[i].length > 8 ? 34 : 44)}>{c.to[i]}</div>
            {busy && <div style={{position: 'absolute', bottom: 30, opacity: ease(frame, land, 5)}}><TypingDots frame={frame + i * 4} color={C.red} /></div>}
          </div>
        );
      })}
      {c.at.map((fl, i) => {
        if (fl == null || frame < fl) return null;
        const t = interpolate(frame, [fl, fl + c.travel], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
        if (t >= 1 && frame > fl + c.travel + 4) return null;
        const [x, y] = bez([top[0], top[1] + 60], [xs[i], top[1] + 260], [xs[i], ny - 6], t);
        return <div key={i} style={{position: 'absolute', left: x - 75, top: y - 36, width: 150, height: 72, borderRadius: 36, background: C.red, ...center, ...font(900, 36, C.white), boxShadow: '0 10px 26px rgba(0,0,0,0.4)', opacity: t >= 1 ? 1 - (frame - fl - c.travel) / 4 : 1}}>{c.token}</div>;
      })}
    </div>
  );
};

// ---------- 6. pick: options appear, a red ring scans and settles on one ----------
const Pick = ({frame, c, f0}) => {
  const N = c.options.length;
  const sized = c.sized; // bigger to smaller circles (models, plans) instead of labelled cards
  const span = !sized && N === 2 ? [250, 710] : [150, 810]; // two labelled options sit closer and bigger (B test, 30 Nov)
  const xs = c.options.map((_, i) => (N === 1 ? 480 : span[0] + ((span[1] - span[0]) * i) / (N - 1)));
  const ds = c.options.map((_, i) => (sized ? 230 - i * (130 / Math.max(1, N - 1)) : N <= 2 ? 270 : 210));
  const cy = 330, open = c.open;
  const order = [N - 1, Math.floor((N - 1) / 2), N - 1, c.pick];
  const keys = [open + 8, open + 16, open + 26, c.at];
  const xsK = order.map((k) => xs[k]);
  const scanX = interpolate(frame, keys, xsK, {...clamp, easing: Easing.inOut(Easing.cubic)});
  const scanD = interpolate(frame, keys, order.map((k) => ds[k]), clamp);
  const picked = frame >= c.at;
  return (
    <div style={{position: 'absolute', inset: 0}}>
      {c.title && <div style={{position: 'absolute', left: 0, right: 0, top: 20, ...center, opacity: ease(frame, f0, 6)}}><Pill text={c.title} size={46} /></div>}
      {c.options.map((o, i) => {
        const p = sp(frame, open + i * 3, {damping: 12, stiffness: 200, mass: 0.6});
        const won = picked && i === c.pick;
        return (
          <div key={i}>
            <div style={{position: 'absolute', left: xs[i] - ds[i] / 2, top: cy - ds[i] / 2, width: ds[i], height: ds[i], borderRadius: sized ? ds[i] / 2 : 40, background: won ? C.red : C.white, opacity: frame < open ? 0 : Math.min(1, p * 1.5) * (picked && !won ? 0.42 : 1), transform: `scale(${p * (won ? 1 + 0.07 * bounce(frame, c.at) : 1)})`, boxShadow: SH, ...center, boxSizing: 'border-box', padding: 14}}>
              {!sized && <div style={{...font(900, (o.length > 7 ? 34 : 44) * (N <= 2 ? 1.25 : 1), won ? C.white : C.ink), textAlign: 'center'}}>{o}</div>}
            </div>
            {sized && o && <div style={{position: 'absolute', left: xs[i] - 150, width: 300, top: cy + 140, textAlign: 'center', ...font(900, 46, C.white), opacity: won ? ease(frame, c.at + 2, 6) : frame >= open ? 0.0 : 0}}>{o}</div>}
          </div>
        );
      })}
      {frame >= open + 8 && (
        <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width={960} height={680}>
          {sized ? <circle cx={scanX} cy={cy} r={scanD / 2 + 24} stroke={C.red} strokeWidth={8} fill="none" /> : <rect x={scanX - scanD / 2 - 18} y={cy - scanD / 2 - 18} width={scanD + 36} height={scanD + 36} rx={52} stroke={C.red} strokeWidth={8} fill="none" />}
        </svg>
      )}
    </div>
  );
};

// ---------- 7. chips: a pill pops in for each thing he lists ----------
const Chips = ({frame, c}) => {
  const size = c.items.length === 1 ? 72 : c.items.length <= 3 ? 56 : 44;
  const rows = [];
  let row = [], len = 0;
  c.items.forEach((it, i) => { const l = it.text.length * size * 0.56 + size * 1.6; if (len + l > 920 && row.length) { rows.push(row); row = []; len = 0; } row.push({...it, i}); len += l + 24; });
  if (row.length) rows.push(row);
  const rowH = size * 2.1 + 34;
  const y0 = 340 - (rows.length * rowH) / 2;
  return (
    <div style={{position: 'absolute', inset: 0}}>
      {rows.map((r, ri) => (
        <div key={ri} style={{position: 'absolute', left: 0, right: 0, top: y0 + ri * rowH, display: 'flex', justifyContent: 'center', gap: 24}}>
          {r.map((it) => {
            const p = bounce(frame, it.at);
            return <div key={it.i} style={{opacity: frame < it.at ? 0 : Math.min(1, p * 2), transform: `scale(${0.4 + 0.6 * p}) translateY(${(1 - p) * 40}px)`}}><Pill text={it.text} red={it.i === c.items.length - 1 && c.last_red !== false} size={size} /></div>;
          })}
        </div>
      ))}
    </div>
  );
};

// ---------- 8. counter: the number he says rolls up digit by digit ----------
const Counter = ({frame, c}) => {
  const digits = String(c.to).split('');
  const H = 230;
  const t = ease(frame, c.at, c.roll);
  return (
    <div style={{position: 'absolute', inset: 0, ...center, flexDirection: 'column'}}>
      <div style={{display: 'flex', alignItems: 'center', background: C.white, borderRadius: 40, padding: '20px 44px', boxShadow: SH, opacity: ease(frame, c.at - 6, 6)}}>
        {c.prefix && <div style={font(900, 170)}>{c.prefix}</div>}
        {digits.map((d, i) => {
          if (!/[0-9]/.test(d)) return <div key={i} style={font(900, 170)}>{d}</div>;
          const target = Number(d) + 10 * (digits.length - i);
          const v = target * Math.min(1, t * (1 + (digits.length - i) * 0.08));
          return (
            <div key={i} style={{height: H, overflow: 'hidden', width: 110}}>
              <div style={{transform: `translateY(${-(v % 10) * H}px)`}}>
                {Array.from({length: 11}).map((_, k) => <div key={k} style={{height: H, ...center, ...font(900, 170, t >= 1 && i === digits.length - 1 ? C.red : C.ink)}}>{k % 10}</div>)}
              </div>
            </div>
          );
        })}
        {c.suffix && <div style={font(900, 120)}>{c.suffix}</div>}
      </div>
      {c.label && <div style={{marginTop: 34, ...font(700, 50, C.white), opacity: ease(frame, c.at + c.roll, 6)}}>{c.label}</div>}
    </div>
  );
};

// ---------- 9. bigword: one word or number lands huge, a small line under ----------
const BigWord = ({frame, c}) => {
  const p = sp(frame, c.at, {damping: 11, stiffness: 240, mass: 0.7});
  const size = c.text.length <= 4 ? 300 : c.text.length <= 7 ? 210 : c.text.length <= 11 ? 150 : 110;
  return (
    <div style={{position: 'absolute', inset: 0, ...center, flexDirection: 'column'}}>
      <div style={{...font(900, size, C.white), letterSpacing: -size * 0.03, transform: `scale(${frame < c.at ? 0 : 1.6 - 0.6 * p})`, opacity: frame < c.at ? 0 : Math.min(1, p * 2), whiteSpace: 'nowrap'}}>{c.text}</div>
      <div style={{marginTop: 10, height: 10, width: 260 * ease(frame, c.at + 4, 10), borderRadius: 5, background: C.red}} />
      {c.sub && <div style={{marginTop: 26, ...font(700, 46, C.white), opacity: ease(frame, c.sub_at, 6)}}>{c.sub}</div>}
    </div>
  );
};

// ---------- 10. phones: options as phones side by side, one gets picked (; made-up posts only) ----------
const Phone = ({x, y, w, i, picked, dim, p, label}) => {
  const h = w * 2.05;
  const tones = ['#2B2B30', '#3A2422', '#22303A', '#2E2A22'];
  return (
    <div style={{position: 'absolute', left: x - w / 2, top: y, width: w, height: h, borderRadius: w * 0.16, background: '#111', boxSizing: 'border-box', border: `${picked ? 9 : 7}px solid ${picked ? C.red : '#2A2A2E'}`, boxShadow: SH, opacity: Math.min(1, p * 1.5) * (dim ? 0.4 : 1), transform: `translateY(${(1 - p) * 120}px) scale(${picked ? 1.06 : 1})`, overflow: 'hidden'}}>
      <div style={{position: 'absolute', left: '50%', top: 10, width: w * 0.28, height: 16, marginLeft: -w * 0.14, borderRadius: 8, background: '#000'}} />
      <div style={{position: 'absolute', left: 14, right: 14, top: 44, height: h * 0.52, borderRadius: 14, background: tones[i % 4], ...center}}>
        {label ? <div style={{...font(900, w * 0.15, C.white), textAlign: 'center', padding: 10}}>{label}</div> : <div style={{width: '50%', height: 14, borderRadius: 7, background: 'rgba(255,255,255,0.55)'}} />}
      </div>
      {[0.66, 0.74, 0.82].map((t, k) => <div key={k} style={{position: 'absolute', left: 18, top: h * t, width: k === 2 ? '40%' : '75%', height: 12, borderRadius: 6, background: '#3A3A40'}} />)}
    </div>
  );
};
const Phones = ({frame, c}) => {
  const N = c.at.length, w = N > 3 ? 170 : N <= 2 ? 290 : 220;
  const xs = c.at.map((_, i) => (N === 1 ? 480 : N === 2 ? 260 + 440 * i : 160 + (640 * i) / (N - 1)));
  const picked = c.pick != null && frame >= c.pick_at;
  return (
    <div style={{position: 'absolute', inset: 0}}>
      {xs.map((x, i) => <Phone key={i} x={x} y={120} w={w} i={i} p={sp(frame, c.at[i])} picked={picked && i === c.pick} dim={picked && i !== c.pick} label={(c.labels || [])[i]} />)}
    </div>
  );
};

// ---------- 11. flow: A -> B -> C, each step on its word, the last one red ----------
const Flow = ({frame, c}) => {
  const N = c.steps.length;
  const vertical = N > 3 || c.steps.some((s) => s.text.length > 9);
  return (
    <div style={{position: 'absolute', inset: 0, ...center, flexDirection: vertical ? 'column' : 'row', gap: vertical ? 22 : 10, transform: vertical ? 'scale(1.35)' : 'none'}}>
      {c.steps.map((s, i) => {
        const p = bounce(frame, s.at);
        const a = i > 0 ? ease(frame, s.at - 4, 6) : 0;
        return (
          <React.Fragment key={i}>
            {i > 0 && (
              <svg width={vertical ? 50 : 80} height={vertical ? 50 : 50} style={{opacity: a, transform: vertical ? 'rotate(90deg)' : 'none'}}><path d="M4 25 H60 M44 10 L62 25 L44 40" stroke={C.white} strokeWidth={7} fill="none" strokeLinecap="round" strokeLinejoin="round" pathLength={100} strokeDasharray="100" strokeDashoffset={100 * (1 - a)} /></svg>
            )}
            <div style={{opacity: frame < s.at ? 0 : Math.min(1, p * 2), transform: `scale(${0.5 + 0.5 * p})`}}><Pill text={s.text} red={i === N - 1} size={vertical ? 46 : 42} /></div>
          </React.Fragment>
        );
      })}
    </div>
  );
};

// ---------- 12. match: each thing goes with another (A -> B rows), the line draws on the word ----------
const Match = ({frame, c, f0}) => {
  c = {...c, f0};
  const N = c.pairs.length, rowH = N > 2 ? 180 : 230, y0 = 340 - (N * rowH) / 2 + rowH / 2;
  return (
    <div style={{position: 'absolute', inset: 0}}>
      {c.pairs.map((pr, i) => {
        const y = y0 + i * rowH;
        const pa = bounce(frame, pr.at), lk = ease(frame, pr.link_at, 5), pb = bounce(frame, pr.link_at + 3);
        return (
          <div key={i}>
            {c.circles ? (() => {
              const d = [190, 150, 110][Math.min(i, 2)] * (i === N - 1 && N > 1 ? 0.75 : 1), cx = 350;
              const lit = frame >= pr.at, pin = sp(frame, c.f0 + 2 + i * 3);
              return (
                <div>
                  <div style={{position: 'absolute', left: cx - d / 2, top: y - d / 2, width: d, height: d, borderRadius: d / 2, background: lit ? C.red : C.white, boxShadow: SH, opacity: Math.min(1, pin * 2), transform: `scale(${pin * (lit ? 1 + 0.07 * pa : 1)})`}} />
                  <div style={{position: 'absolute', left: cx - d / 2 - 200, width: 200 - 20, top: y - 30, textAlign: 'right', ...font(900, 48, C.white), opacity: lit ? ease(frame, pr.at, 6) : 0}}>{pr.a}</div>
                </div>
              );
            })() : (
              <div style={{position: 'absolute', left: 20, width: 400, top: y - 60, height: 120, display: 'flex', justifyContent: 'flex-end', opacity: frame < pr.at ? 0 : Math.min(1, pa * 2), transform: `scale(${0.6 + 0.4 * pa})`}}><Pill text={pr.a} red={frame >= pr.at} size={52} /></div>
            )}
            <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width={960} height={680}>
              <path d={`M${c.circles ? 350 + ([190, 150, 110][Math.min(i, 2)] * (i === N - 1 && N > 1 ? 0.75 : 1)) / 2 + 18 : 440} ${y} H${520}`} stroke={C.red} strokeWidth={9} strokeLinecap="round" pathLength={100} strokeDasharray="100" strokeDashoffset={100 * (1 - lk)} />
              <path d={`M505 ${y - 16} L${524} ${y} L505 ${y + 16}`} stroke={C.red} strokeWidth={9} fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={lk > 0.95 ? 1 : 0} />
            </svg>
            <div style={{position: 'absolute', left: 545, width: 400, top: y - 60, height: 120, display: 'flex', opacity: frame < pr.link_at + 3 ? 0 : Math.min(1, pb * 2.5), transform: `translateX(${(1 - pb) * -30}px)`}}><Pill text={pr.b} size={52} /></div>
          </div>
        );
      })}
    </div>
  );
};

// a real clip (not used by reel-kit)
export const BrollMedia = ({c, f0, style}) => (c.file ? (
  <Sequence from={f0} durationInFrames={c.frames} layout="none">
    <OffthreadVideo src={staticFile(c.file)} muted style={{width: '100%', height: '100%', objectFit: 'cover', ...style}} />
  </Sequence>
) : (
  <div style={{width: '100%', height: '100%', background: '#1C1C20', ...center, padding: 40, boxSizing: 'border-box', ...style}}>
    <div style={{...font(700, 34, C.muted), textAlign: 'center'}}>AI b-roll: {c.prompt.split('.')[0]}.</div>
  </div>
));
const Broll = ({c, s0}) => (
  <div style={{position: 'absolute', left: 40, top: 20, width: 880, height: 640, borderRadius: 36, overflow: 'hidden', boxShadow: SH}}>
    <BrollMedia c={c} f0={s0} />
  </div>
);

export const CARDS = {result: Result, switch: Switch, prompt: Prompt, checklist: Checklist, fanout: Fanout, pick: Pick, chips: Chips, counter: Counter, bigword: BigWord, phones: Phones, flow: Flow, match: Match, broll: Broll};
