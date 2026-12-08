/* kit.js - drawing helpers for immediate-mode SVG cartoon scenes.
   A scene rebuilds its whole <svg> markup every frame from time t (ms), so every frame is a
   pure function of t (deterministic, seekable, parallel-renderable).
   Depends on anim.js (window.A). Exposes window.K. */
(function () {
  const { clamp, E } = window.A;
  const W = 1080, H = 1920, CX = 540, CY = 960;

  // --- deterministic noise -------------------------------------------------------------
  const hash = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
  const rng = seed => { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };
  // smooth 1D value noise in [-1,1]
  const noise1 = x => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return (hash(i) * (1 - u) + hash(i + 1) * u) * 2 - 1; };
  // handheld-style camera drift (px) for time t
  const drift = (t, amp = 4, speed = 0.0006, seed = 0) => [noise1(t * speed + seed) * amp, noise1(t * speed + seed + 57.3) * amp];
  // decaying shake after an impact at t0
  const shake = (t, t0, amp = 18, dur = 380, freq = 0.09) => {
    if (t < t0 || t > t0 + dur) return [0, 0];
    const k = 1 - (t - t0) / dur, d = k * k * amp; return [Math.sin((t - t0) * freq) * d, Math.cos((t - t0) * freq * 1.3) * d * 0.7];
  };

  // --- camera + parallax ---------------------------------------------------------------
  // cam = {x, y, s, r}: world point (x,y) is placed at screen centre, zoom s, roll r (deg).
  // depth k: 1 = subject plane, <1 farther (moves/zooms less), >1 nearer (moves/zooms more).
  const layer = (cam, k = 1) => {
    const s = 1 + (cam.s - 1) * k, x = CX + (cam.x - CX) * k, y = CY + (cam.y - CY) * k;
    return `translate(${CX} ${CY}) rotate(${(cam.r || 0) * k}) scale(${s}) translate(${-x} ${-y})`;
  };
  // interpolate camera keys [[tMs,{x,y,s,r}],...]
  const camAt = (t, keys, ease = 'inOutCubic') => {
    if (t <= keys[0][0]) return { ...keys[0][1] };
    for (let i = 1; i < keys.length; i++) if (t <= keys[i][0]) {
      const [t0, a] = keys[i - 1], [t1, b, e] = keys[i]; const k = E[e || ease]((t - t0) / (t1 - t0));
      const o = {}; for (const key of ['x', 'y', 's', 'r']) o[key] = (a[key] ?? 0) + ((b[key] ?? 0) - (a[key] ?? 0)) * k; return o;
    }
    return { ...keys[keys.length - 1][1] };
  };

  // --- shape helpers -------------------------------------------------------------------
  const f2 = v => Math.round(v * 100) / 100;
  const g = (tr, inner, extra = '') => `<g transform="${tr}" ${extra}>${inner}</g>`;
  const rr = (x, y, w, h, r, attrs) => `<rect x="${f2(x)}" y="${f2(y)}" width="${f2(w)}" height="${f2(h)}" rx="${r}" ${attrs}/>`;
  const el = (cx, cy, rx, ry, attrs) => `<ellipse cx="${f2(cx)}" cy="${f2(cy)}" rx="${f2(rx)}" ry="${f2(ry)}" ${attrs}/>`;
  const circ = (cx, cy, r, attrs) => `<circle cx="${f2(cx)}" cy="${f2(cy)}" r="${f2(r)}" ${attrs}/>`;
  const path = (d, attrs) => `<path d="${d}" ${attrs}/>`;
  const lin = (id, stops, x1 = 0, y1 = 0, x2 = 0, y2 = 1) => `<linearGradient id="${id}" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}">${stops.map(([o, c, a = 1]) => `<stop offset="${o}" stop-color="${c}" stop-opacity="${a}"/>`).join('')}</linearGradient>`;
  const rad = (id, stops, cx = .5, cy = .5, r = .5, fx, fy) => `<radialGradient id="${id}" cx="${cx}" cy="${cy}" r="${r}"${fx != null ? ` fx="${fx}" fy="${fy}"` : ''}>${stops.map(([o, c, a = 1]) => `<stop offset="${o}" stop-color="${c}" stop-opacity="${a}"/>`).join('')}</radialGradient>`;
  // soft contact / cast shadow
  const shadow = (cx, cy, rx, ry, a = .45) => el(cx, cy, rx, ry, `fill="#000" opacity="${a}" filter="url(#blur12)"`);
  // tapered brush stroke along a quadratic curve: variable line weight (thick middle, thin ends)
  const taper = (x1, y1, qx, qy, x2, y2, w, fill) => {
    const nx = -(y2 - y1), ny = x2 - x1, L = Math.hypot(nx, ny) || 1, ox = nx / L * w / 2, oy = ny / L * w / 2;
    return `<path d="M${f2(x1)} ${f2(y1)} Q${f2(qx + ox)} ${f2(qy + oy)} ${f2(x2)} ${f2(y2)} Q${f2(qx - ox)} ${f2(qy - oy)} ${f2(x1)} ${f2(y1)}Z" fill="${fill}"/>`;
  };

  // --- shared <defs>: filters + textures used by every scene -----------------------------
  const defs = () => `
    <filter id="blur3" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3"/></filter>
    <filter id="blur6" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6"/></filter>
    <filter id="blur12" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="12"/></filter>
    <filter id="blur24" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="24"/></filter>
    <filter id="dof" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="14"/></filter>
    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="10" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <filter id="grainF" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="SEED"/><feColorMatrix values="0 0 0 0 .5 0 0 0 0 .5 0 0 0 0 .5 0 0 0 .09 0"/></filter>
    <filter id="plaster" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".012 .02" numOctaves="4" seed="3"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .55 -.18"/></filter>
    <filter id="speckle" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".6" numOctaves="1" seed="9"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.6 .9"/></filter>
    <filter id="brushed" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".004 .6" numOctaves="2" seed="5"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .5 -.2"/></filter>
    <filter id="sepia"><feColorMatrix type="matrix" values=".45 .7 .18 0 .02  .38 .62 .15 0 0  .28 .48 .12 0 -.02  0 0 0 1 0"/></filter>
    <filter id="rough" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".04" numOctaves="2" seed="2"/><feDisplacementMap in="SourceGraphic" scale="5"/></filter>
    ${rad('vig', [[.5, '#000', 0], [1, '#000', .72]], .5, .46, .78)}
  `;
  // film grain overlay (seed changes per frame so it "boils")
  const grain = (t, a = 1) => `<rect width="${W}" height="${H}" filter="url(#grainF)" opacity="${a}"/>`;
  const vignette = (a = 1) => `<rect width="${W}" height="${H}" fill="url(#vig)" opacity="${a}"/>`;

  // floating dust motes in a light beam (deterministic)
  const dust = (t, n, box, seed = 1, color = '#ffe6b8') => {
    const r = rng(seed); let s = '';
    for (let i = 0; i < n; i++) {
      const x0 = box[0] + r() * box[2], y0 = box[1] + r() * box[3], sp = .01 + r() * .02, rad = 1.2 + r() * 2.8, ph = r() * 1000;
      const x = box[0] + ((x0 - box[0] + t * sp * .6 + noise1((t + ph) * .0004) * 30) % box[2] + box[2]) % box[2];
      const y = box[1] + ((y0 - box[1] - t * sp + box[3] * 10) % box[3]);
      const tw = .35 + .45 * (0.5 + 0.5 * Math.sin((t + ph) * .003));
      s += circ(x, y, rad, `fill="${color}" opacity="${f2(tw)}"`);
    }
    return s;
  };
  // smoke puffs rising from (x,y) starting at t0 (ms)
  const smoke = (t, t0, x, y, n = 10, seed = 3, scale = 1, color = '#8b8f93') => {
    if (t < t0) return ''; const r = rng(seed); let s = '';
    for (let i = 0; i < n; i++) {
      const born = t0 + i * 170 + r() * 120, life = 1700 + r() * 700, age = t - born; const dx = (r() - .5) * 60, wob = r() * 6;
      if (age < 0 || age > life) continue; const k = age / life;
      const px = x + dx * k + Math.sin(k * 5 + wob) * 18 * scale, py = y - k * 260 * scale, rr_ = (16 + k * 60) * scale;
      s += circ(px, py, rr_, `fill="${color}" opacity="${f2((1 - k) * .55 * Math.min(1, age / 200))}" filter="url(#blur6)"`);
    }
    return s;
  };
  // electric spark burst at (x,y) for age a in ms (0..dur)
  const spark = (t, t0, x, y, size = 1, dur = 420, seed = 7) => {
    const a = t - t0; if (a < 0 || a > dur) return ''; const k = a / dur, r = rng(seed + Math.floor(a / 40));
    let s = circ(x, y, 90 * size * (1 - k * .5), `fill="#fff3a0" opacity="${f2((1 - k) * .8)}" filter="url(#blur12)"`);
    for (let i = 0; i < 9; i++) {
      const ang = r() * Math.PI * 2, len = (40 + r() * 90) * size * (0.4 + k), x2 = x + Math.cos(ang) * len, y2 = y + Math.sin(ang) * len;
      const mx = (x + x2) / 2 + (r() - .5) * 30 * size, my = (y + y2) / 2 + (r() - .5) * 30 * size;
      s += `<polyline points="${f2(x)},${f2(y)} ${f2(mx)},${f2(my)} ${f2(x2)},${f2(y2)}" fill="none" stroke="#fffbe0" stroke-width="${f2(4 * size * (1 - k) + 1)}" stroke-linecap="round" opacity="${f2(1 - k)}"/>`;
    }
    s += circ(x, y, 22 * size * (1 - k), `fill="#fff" opacity="${f2(1 - k)}"`);
    return s;
  };
  // caption (Poppins pill, keyword colour) as HTML overlay; returns style for a pre-created div.
  // caps: [{t0,t1,html}] (seconds); builds divs once, animates per frame.
  let capBuilt = false;
  const captions = (t, caps, opts = {}) => {
    const root = document.getElementById('caps'); if (!root) return;
    if (!capBuilt) { root.innerHTML = caps.map((c, i) => `<div class="cap" id="cap${i}"><span>${c.html}</span></div>`).join(''); capBuilt = true; }
    caps.forEach((c, i) => {
      const d = document.getElementById('cap' + i), t0 = c.t0 * 1000, t1 = c.t1 * 1000; let o = 0, s = .7, y = 30;
      if (t >= t0 && t < t1) {
        const k = clamp((t - t0) / 240, 0, 1); o = clamp((t - t0) / 90, 0, 1); s = .7 + .3 * E.outBack(k); y = 30 * (1 - E.outCubic(k));
        if (t > t1 - 140) { const k2 = (t1 - t) / 140; o = k2; y = -12 * (1 - k2); }
      }
      // auto-fit: long lines shrink to the safe width (1000 px)
      if (!d.dataset.fit) { const w = d.firstChild.offsetWidth; d.dataset.fit = String(Math.min(1, (opts.maxW || 1000) / Math.max(1, w))); }
      s *= +d.dataset.fit;
      d.style.opacity = o; d.style.transform = `translate(-50%,0) translateY(${y}px) scale(${s})`;
      if (c.y != null) d.style.top = c.y + 'px';
      // keyword <b> pops when its time comes (data-t on <b>, seconds)
      d.querySelectorAll('b[data-t]').forEach(b => { const kt = +b.dataset.t * 1000, kk = clamp((t - kt) / 220, 0, 1); b.style.transform = `translateY(${-10 * Math.sin(kk * Math.PI)}px)`; b.style.color = t >= kt ? '' : '#fff'; });
    });
  };
  window.K = { W, H, CX, CY, hash, rng, noise1, drift, shake, layer, camAt, f2, g, rr, el, circ, path, lin, rad, shadow, taper, defs, grain, vignette, dust, smoke, spark, captions };
})();
