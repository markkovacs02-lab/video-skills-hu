/* "Hosszabbító Hugó" - original upright power-strip character (glossy white plastic, 4 Schuko sockets,
   red rocker switch on top like a tuft, cable tail). Origin = bottom centre (stands on a surface), height 660.
   Call powerStripDefs() once inside <defs>. Socket centres (local): PS_SOCKETS.
   p = { t, m, open, look:[x,y], brow, browAng, frown, heat (0..1), sweat, sx, sy, rot, eyes:'n'|'wide'|'x',
         plugs:[{slot, color, k (0..1 insertion), to:[x,y] cable end (local), side:-1|1, stack (adapter tower count)}] } */
(function () {
  const { f2, rr, el, circ, path, lin, rad } = window.K;
  const INK = '#23303a';
  window.PS_SOCKETS = [-360, -262, -164, -66];
  window.powerStripDefs = () => `
    ${lin('psBody', [[0, '#ffffff'], [.35, '#f3f5f6'], [.75, '#dfe4e7'], [1, '#b9c2c8']], 0, 0, 1, 0)}
    ${lin('psHot', [[0, '#ffd0c0'], [.5, '#ff9a80'], [1, '#d9573a']], 0, 0, 1, 0)}
    ${rad('psSock', [[0, '#c9d0d4'], [.7, '#e9edef'], [1, '#ffffff']], .5, .45, .6)}
    ${lin('psSwitch', [[0, '#ff5a4a'], [1, '#b3160c']])}
    ${rad('psEye', [[0, '#ffffff'], [.8, '#f1f4f6'], [1, '#c7d0d6']], .4, .35, .7)}
    ${rad('psHeatGlow', [[0, '#ff6a3a', .7], [1, '#ff6a3a', 0]])}
  `;
  const plug = (pl, t) => {
    const y = window.PS_SOCKETS[pl.slot], k = Math.max(0, Math.min(1, pl.k)), s = pl.side || 1;
    if (k <= .001) return '';
    // plug flies in from its cable end: interpolate position from `to` to the socket
    const px = pl.to[0] + (0 - pl.to[0]) * k, py = pl.to[1] + (y - pl.to[1]) * k;
    const jig = pl.buzz ? Math.sin(t * .09 + pl.slot) * 3 : 0;
    const cx1 = pl.to[0] * .55, cy1 = Math.max(y, pl.to[1]) + 120;
    let stack = '';
    for (let i = 0; i < (pl.stack || 0); i++) stack += `<g transform="translate(${f2(px + s * (78 + i * 64))} ${f2(py + jig)})">${rr(-34, -34, 68, 68, 14, `fill="#f4f4f0" stroke="${INK}" stroke-width="5"`)}${circ(0, 0, 18, 'fill="#d5dade"')}${circ(-7, 0, 4, `fill="${INK}"`)}${circ(7, 0, 4, `fill="${INK}"`)}</g>`;
    return `<path d="M${f2(px + s * 30)} ${f2(py)} C${f2(cx1)} ${f2(cy1)} ${f2(pl.to[0])} ${f2(pl.to[1] + 60)} ${f2(pl.to[0])} ${f2(pl.to[1])}" stroke="${INK}" stroke-width="16" fill="none" stroke-linecap="round"/>
      <path d="M${f2(px + s * 30)} ${f2(py)} C${f2(cx1)} ${f2(cy1)} ${f2(pl.to[0])} ${f2(pl.to[1] + 60)} ${f2(pl.to[0])} ${f2(pl.to[1])}" stroke="${pl.color}" stroke-width="9" fill="none" stroke-linecap="round"/>
      ${stack}
      <g transform="translate(${f2(px)} ${f2(py + jig)})">
        ${el(4, 6, 44, 44, 'fill="#000" opacity=".25" filter="url(#blur6)"')}
        ${circ(0, 0, 44, `fill="${pl.color}" stroke="${INK}" stroke-width="6"`)}${circ(0, 0, 30, 'fill="#fff" opacity=".18"')}
        ${rr(s > 0 ? 26 : -60, -16, 34, 32, 10, `fill="${pl.color}" stroke="${INK}" stroke-width="5"`)}
        ${el(-14, -16, 14, 8, 'fill="#fff" opacity=".5"')}</g>`;
  };
  window.powerStrip = function (p = {}) {
    const t = p.t || 0, heat = Math.max(0, Math.min(1, p.heat || 0)), m = Math.max(0, Math.min(1, p.m || 0));
    const lx = p.look?.[0] || 0, ly = p.look?.[1] || 0, open = p.eyes === 'wide' ? 1.1 : (p.open ?? 1);
    const W = 250, H = 660, x0 = -W / 2;
    const face = (() => {
      let e = '';
      for (const s of [-1, 1]) {
        const ex = s * 52, ey = -540, id = 'psE' + (s < 0 ? 'L' : 'R');
        const ry = 40, top = ey - ry + 2 * ry * (1 - Math.min(1, open));
        let pup;
        if (p.eyes === 'x') pup = `<path d="M${ex - 18} ${ey - 18} L${ex + 18} ${ey + 18} M${ex + 18} ${ey - 18} L${ex - 18} ${ey + 18}" stroke="${INK}" stroke-width="9" stroke-linecap="round"/>`;
        else pup = `${circ(ex + lx * 12, ey + ly * 12 + 4, p.eyes === 'wide' ? 12 : 17, `fill="${INK}"`)}${circ(ex + lx * 12 + 6, ey + ly * 12 - 3, 6, 'fill="#fff"')}`;
        e += `<clipPath id="${id}"><ellipse cx="${ex}" cy="${ey}" rx="34" ry="${ry}"/></clipPath>
          ${el(ex, ey, 34, ry, 'fill="url(#psEye)"')}<g clip-path="url(#${id})">${pup}<rect x="${ex - 40}" y="${ey - 50}" width="80" height="${f2(Math.max(0, top - (ey - 50)))}" fill="${heat > .5 ? '#ffb8a2' : '#eef1f3'}"/><path d="M${ex - 40} ${f2(top)} H${ex + 40}" stroke="${INK}" stroke-width="6"/></g>
          ${el(ex, ey, 34, ry, `fill="none" stroke="${INK}" stroke-width="6"`)}
          <g transform="translate(0 ${f2(-(p.brow || 0) * 14)}) rotate(${f2(s * (p.browAng || 0) * 14)} ${ex} ${ey - 58})"><path d="M${ex - 30} ${ey - 56} Q${ex} ${ey - 70} ${ex + 30} ${ey - 56}" stroke="${INK}" stroke-width="9" fill="none" stroke-linecap="round"/></g>`;
      }
      const fr = p.frown ?? 0, hw = 46, cy = -462 + fr * 10, up = -470 - fr * 4, lo = cy + 6 + m * 70;
      const mouth = m < .05
        ? `<path d="M${-hw} ${f2(cy)} Q0 ${f2(up + 16 - fr * 26)} ${hw} ${f2(cy)}" stroke="${INK}" stroke-width="8" fill="none" stroke-linecap="round"/>`
        : `<path d="M${-hw} ${f2(cy)} Q0 ${f2(up)} ${hw} ${f2(cy)} Q${hw * .7} ${f2(lo)} 0 ${f2(lo)} Q${-hw * .7} ${f2(lo)} ${-hw} ${f2(cy)}Z" fill="#6a1a1a" stroke="${INK}" stroke-width="7" stroke-linejoin="round"/>
           <path d="M${-hw * .7} ${f2(cy - 2)} Q0 ${f2(up + 6)} ${hw * .7} ${f2(cy - 2)} L${hw * .66} ${f2(cy + 8)} Q0 ${f2(up + 14)} ${-hw * .66} ${f2(cy + 8)}Z" fill="#fff"/>
           ${el(0, f2(lo - 12), 22, 10, 'fill="#e26b6b"')}`;
      return e + mouth + el(-92, -472, 22, 12, `fill="#ff8a8a" opacity="${f2(.25 + heat * .5)}" filter="url(#blur3)"`) + el(92, -472, 22, 12, `fill="#ff8a8a" opacity="${f2(.25 + heat * .5)}" filter="url(#blur3)"`);
    })();
    const sockets = window.PS_SOCKETS.map(y => `
      ${circ(0, y, 44, 'fill="url(#psSock)" stroke="#9aa5ac" stroke-width="4"')}${circ(2, y + 3, 34, 'fill="#000" opacity=".12" filter="url(#blur3)"')}
      ${circ(0, y, 32, 'fill="#e4e8ea"')}${circ(-12, y, 6, `fill="${INK}"`)}${circ(12, y, 6, `fill="${INK}"`)}
      ${rr(-4, y - 40, 8, 12, 2, 'fill="#aab4ba"')}${rr(-4, y + 28, 8, 12, 2, 'fill="#aab4ba"')}`).join('');
    const sweat = p.sweat ? [[-140, -560, 0], [138, -500, 400], [-136, -300, 800]].map(([x, y, ph]) => {
      const a = ((t + ph) % 1100) / 1100; return `<g transform="translate(${x} ${f2(y + a * 90)})" opacity="${f2(p.sweat * (1 - a))}"><path d="M0 -20 C8 -6 12 4 12 10 C12 20 -12 20 -12 10 C-12 4 -8 -6 0 -20z" fill="#bfe6ff" stroke="#4d8fc4" stroke-width="3"/></g>`;
    }).join('') : '';
    const shimmer = heat > .4 ? Array.from({ length: 3 }, (_, i) => { const ph = t * .004 + i * 2; return `<path d="M${-60 + i * 60} -700 q14 -30 0 -60 q-14 -30 0 -60" stroke="#fff" stroke-width="6" fill="none" opacity="${f2((heat - .4) * .8 * (.5 + .5 * Math.sin(ph)))}" transform="translate(${f2(Math.sin(ph) * 8)} ${f2(-((t * .05 + i * 30) % 40))})"/>`; }).join('') : '';
    return `<g transform="rotate(${f2(p.rot || 0)}) scale(${f2(p.sx || 1)} ${f2(p.sy || 1)})">
      ${el(0, 4, 190, 26, 'fill="#000" opacity=".3" filter="url(#blur12)"')}
      ${heat > .05 ? el(0, -330, 260, 420, `fill="url(#psHeatGlow)" opacity="${f2(heat)}" filter="url(#blur24)"`) : ''}
      <path d="M-40 -6 C-120 40 -300 30 -420 -40" stroke="${INK}" stroke-width="26" fill="none" stroke-linecap="round"/><path d="M-40 -6 C-120 40 -300 30 -420 -40" stroke="#f2f4f5" stroke-width="16" fill="none" stroke-linecap="round"/>
      ${rr(x0 + 8, -H + 10, W, H, 60, `fill="${INK}"`)}
      ${rr(x0, -H, W, H, 60, 'fill="url(#psBody)"')}
      ${rr(x0, -H, W, H, 60, `fill="url(#psHot)" opacity="${f2(heat * .9)}"`)}
      ${rr(x0 + 26, -H + 30, 26, H - 80, 13, 'fill="#fff" opacity=".75"')}
      ${rr(x0, -H, W, H, 60, `fill="none" stroke="${INK}" stroke-width="7"`)}
      <g transform="translate(0 ${-H})">${rr(-46, -34, 92, 50, 16, `fill="url(#psSwitch)" stroke="${INK}" stroke-width="6"`)}${rr(-34, -28, 40, 14, 7, 'fill="#fff" opacity=".45"')}
        ${circ(0, -8, 30, `fill="#ff5a4a" opacity="${f2(.25 + .2 * Math.sin(t * .01))}" filter="url(#blur6)"`)}</g>
      ${face}${sockets}
      ${(p.plugs || []).map(pl => plug(pl, t)).join('')}
      ${sweat}${shimmer}</g>`;
  };
})();
