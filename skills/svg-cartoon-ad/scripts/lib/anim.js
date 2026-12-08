/* anim.js - tiny deterministic animation runtime for SVG/HTML cartoon ads.
   Everything is a pure function of time t (ms). render.cjs calls window.__seek(t) per frame.
   Scene files define window.SCENE = { update(t), ready? } and load TIMELINE (timeline.json)
   which carries narration/mouth track, captions, sfx markers, duration. */
(function () {
  const E = {
    linear: t => t,
    inQuad: t => t * t, outQuad: t => t * (2 - t), inOutQuad: t => t < .5 ? 2 * t * t : -1 + (4 - 2 * t) * t,
    outCubic: t => 1 - Math.pow(1 - t, 3), inCubic: t => t * t * t, inOutCubic: t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2,
    outBack: t => { const c = 1.70158, d = c + 1; return 1 + d * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); },
    inBack: t => { const c = 1.70158, d = c + 1; return d * t * t * t - c * t * t; },
    outElastic: t => t === 0 ? 0 : t === 1 ? 1 : Math.pow(2, -10 * t) * Math.sin((t * 10 - .75) * (2 * Math.PI / 3)) + 1,
    outBounce: t => { const n = 7.5625, d = 2.75; if (t < 1 / d) return n * t * t; if (t < 2 / d) return n * (t -= 1.5 / d) * t + .75; if (t < 2.5 / d) return n * (t -= 2.25 / d) * t + .9375; return n * (t -= 2.625 / d) * t + .984375; },
  };
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  // value of a tween from `from` to `to` between t0..t1 (ms); holds outside the range
  const tw = (t, t0, t1, from, to, ease = 'outCubic') => {
    if (t <= t0) return from; if (t >= t1) return to;
    const k = E[ease]((t - t0) / (t1 - t0)); return from + (to - from) * k;
  };
  // multi-key tween: keys = [[t, value, ease?], ...]
  const kf = (t, keys) => {
    if (t <= keys[0][0]) return keys[0][1];
    for (let i = 1; i < keys.length; i++) if (t <= keys[i][0]) return tw(t, keys[i - 1][0], keys[i][0], keys[i - 1][1], keys[i][1], keys[i][2] || 'inOutCubic');
    return keys[keys.length - 1][1];
  };
  const osc = (t, period, amp = 1, phase = 0) => Math.sin((t / period) * Math.PI * 2 + phase) * amp;
  // squash & stretch: returns {sx, sy} keeping volume; s>1 stretch vertical, s<1 squash
  const squash = s => ({ sx: 1 / Math.sqrt(s), sy: s });
  const within = (t, t0, t1) => t >= t0 && t < t1;
  // blink: closed for ~90ms every `every` ms with deterministic jitter from seed
  const blink = (t, every = 3200, seed = 0) => { const p = (t + seed * 731) % every; return p < 90 ? .06 : (p < 140 ? .5 : 1); };
  const T = window.TIMELINE || { fps: 30, duration: 8, mouth: [], captions: [], sfx: [] };
  const mouthAt = t => { const i = Math.floor(t / 1000 * T.fps); return T.mouth[i] || 0; };
  const setT = (el, s) => el && el.setAttribute('transform', s);
  const setS = (el, k, v) => el && el.style.setProperty(k, v);
  const q = s => document.querySelector(s); const qa = s => Array.from(document.querySelectorAll(s));
  // captions: divs .cap with data-t0 data-t1 (ms); pop in with outBack, fade out
  function captions(t) {
    qa('.cap').forEach(c => {
      const t0 = +c.dataset.t0, t1 = +c.dataset.t1, dIn = 260, dOut = 180;
      let o = 0, s = .8, y = 24;
      if (t >= t0 && t < t1) { const k = clamp((t - t0) / dIn, 0, 1); o = clamp((t - t0) / 120, 0, 1); s = .8 + .2 * E.outBack(k); y = 24 * (1 - E.outCubic(k)); if (t > t1 - dOut) { const k2 = (t1 - t) / dOut; o = k2; s = 1 - .05 * (1 - k2); } }
      c.style.opacity = o; c.style.transform = `translate(-50%,0) translateY(${y}px) scale(${s})`;
    });
  }
  window.A = { E, clamp, tw, kf, osc, squash, within, blink, mouthAt, setT, setS, q, qa, captions, T };
  window.__seek = function (t) { captions(t); if (window.SCENE && window.SCENE.update) window.SCENE.update(t); };
  window.__ready = false;
  window.addEventListener('load', () => { (document.fonts ? document.fonts.ready : Promise.resolve()).then(() => { window.__seek(0); window.__ready = true; }); });
})();
