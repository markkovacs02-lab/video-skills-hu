/* "Lenke" - original retro pendant lamp character (mustard enamel dome shade, face on the shade,
   glowing bulb underneath, braided cord). Origin = ceiling mount point; the lamp hangs downward.
   lamp(p) returns SVG; call lampDefs() once inside <defs>.
   p = { t, m, open, look:[x,y], brow, browAng, frown, eyes:'n'|'wide'|'x'|'scared', light (0..1 bulb), swing (deg),
         cord (length, default 520), sweat, sx, sy, spark (ms timestamp for a spark at the ceiling rose) } */
(function () {
  const { f2, rr, el, circ, path, lin, rad } = window.K;
  const INK = '#2a1e12';
  window.lampDefs = () => `
    ${lin('lpShade', [[0, '#8a5a12'], [.25, '#f2c14e'], [.5, '#ffd978'], [.8, '#d99a28'], [1, '#6b4208']], 0, 0, 1, 0)}
    ${lin('lpInner', [[0, '#fff3c4'], [1, '#e8b050']])}
    ${rad('lpBulb', [[0, '#ffffff'], [.4, '#fff6d0'], [1, '#ffcf6a']], .45, .4, .6)}
    ${rad('lpBulbOff', [[0, '#e9e6de'], [1, '#9c978c']], .45, .4, .6)}
    ${rad('lpGlow', [[0, '#fff1c0', .95], [.35, '#ffd27a', .45], [1, '#ffb347', 0]])}
    ${rad('lpEye', [[0, '#fffdf6'], [.8, '#f6efdc'], [1, '#d8c9a4']], .4, .35, .7)}
  `;
  window.lamp = function (p = {}) {
    const t = p.t || 0, L = p.cord ?? 520, light = Math.max(0, Math.min(1, p.light ?? 1)), m = Math.max(0, Math.min(1, p.m || 0));
    const lx = p.look?.[0] || 0, ly = p.look?.[1] || 0, open = p.eyes === 'wide' || p.eyes === 'scared' ? 1.1 : (p.open ?? 1);
    let cord = ''; for (let i = 0; i < L; i += 22) cord += `<ellipse cx="0" cy="${i + 11}" rx="7" ry="12" fill="${i % 44 ? '#6b5a44' : '#4a3c2c'}"/>`;
    const eye = s => {
      const ex = s * 72, ey = -140, id = 'lpE' + (s < 0 ? 'L' : 'R'), ry = 34, top = ey - ry + 2 * ry * (1 - Math.min(1, open));
      const pr = p.eyes === 'scared' ? 8 : p.eyes === 'wide' ? 11 : 15;
      const pup = p.eyes === 'x' ? `<path d="M${ex - 16} ${ey - 16} L${ex + 16} ${ey + 16} M${ex + 16} ${ey - 16} L${ex - 16} ${ey + 16}" stroke="${INK}" stroke-width="8" stroke-linecap="round"/>`
        : `${circ(ex + lx * 10, ey + ly * 10 + 3, pr, `fill="${INK}"`)}${circ(ex + lx * 10 + 5, ey + ly * 10 - 3, 5, 'fill="#fff"')}`;
      return `<clipPath id="${id}"><ellipse cx="${ex}" cy="${ey}" rx="30" ry="${ry}"/></clipPath>
        ${el(ex, ey, 30, ry, 'fill="url(#lpEye)"')}<g clip-path="url(#${id})">${pup}<rect x="${ex - 36}" y="${ey - 44}" width="72" height="${f2(Math.max(0, top - (ey - 44)))}" fill="#e2ad3c"/><path d="M${ex - 36} ${f2(top)} H${ex + 36}" stroke="${INK}" stroke-width="5"/></g>
        ${el(ex, ey, 30, ry, `fill="none" stroke="${INK}" stroke-width="6"`)}
        <g transform="translate(0 ${f2(-(p.brow || 0) * 12)}) rotate(${f2(s * (p.browAng || 0) * 16)} ${ex} ${ey - 48})"><path d="M${ex - 26} ${ey - 46} Q${ex} ${ey - 60} ${ex + 26} ${ey - 46}" stroke="${INK}" stroke-width="8" fill="none" stroke-linecap="round"/></g>`;
    };
    const fr = p.frown ?? 0, hw = 44, cy = -66 + fr * 8, up = -74, lo = cy + 4 + m * 58;
    const mouth = m < .05
      ? `<path d="M${-hw} ${f2(cy)} Q0 ${f2(up + 18 - fr * 26)} ${hw} ${f2(cy)}" stroke="${INK}" stroke-width="7" fill="none" stroke-linecap="round"/>`
      : `<path d="M${-hw} ${f2(cy)} Q0 ${f2(up)} ${hw} ${f2(cy)} Q${hw * .7} ${f2(lo)} 0 ${f2(lo)} Q${-hw * .7} ${f2(lo)} ${-hw} ${f2(cy)}Z" fill="#5a1a10" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>${el(0, f2(lo - 10), 18, 8, 'fill="#d9645a"')}`;
    const glow = light > .02 ? `${el(0, 60, 420 * (.6 + .4 * light), 360 * (.6 + .4 * light), `fill="url(#lpGlow)" opacity="${f2(light)}"`)}` : '';
    const sweat = p.sweat ? `<g opacity="${f2(p.sweat)}" transform="translate(150 ${f2(-190 + (t % 900) / 900 * 50)})"><path d="M0 -18 C8 -6 11 3 11 9 C11 18 -11 18 -11 9 C-11 3 -8 -6 0 -18z" fill="#bfe6ff" stroke="#4d8fc4" stroke-width="3"/></g>` : '';
    return `<g>
      ${rr(-60, -18, 120, 30, 10, `fill="#d8d2c4" stroke="${INK}" stroke-width="5"`)}
      ${p.spark != null ? window.K.spark(t, p.spark, 0, 10, .8, 420, 13) : ''}
      <g transform="rotate(${f2(p.swing || 0)})">
        ${cord}
        <g transform="translate(0 ${L + 260}) scale(${f2(p.sx || 1)} ${f2(p.sy || 1)})">
          ${glow}
          ${circ(0, 44, 52, `fill="url(#${light > .15 ? 'lpBulb' : 'lpBulbOff'})" stroke="#8a7a5a" stroke-width="4"`)}${el(-16, 30, 12, 18, 'fill="#fff" opacity=".7"')}
          ${rr(-44, -268, 88, 40, 12, `fill="#3a2e22" stroke="${INK}" stroke-width="5"`)}
          <path d="M-238 0 C-236 -150 -150 -236 0 -240 C150 -236 236 -150 238 0 Z" fill="url(#lpShade)" stroke="${INK}" stroke-width="7" stroke-linejoin="round"/>
          <path d="M-170 -60 C-168 -150 -110 -206 -40 -222" stroke="#fff6d8" stroke-width="12" fill="none" opacity=".55" stroke-linecap="round"/>
          ${el(0, 0, 240, 36, `fill="url(#lpInner)" stroke="${INK}" stroke-width="7"`)}
          ${el(0, 4, 200, 24, `fill="#fff8e0" opacity="${f2(.3 + light * .6)}"`)}
          ${eye(-1)}${eye(1)}${mouth}${sweat}
        </g>
      </g></g>`;
  };
})();
