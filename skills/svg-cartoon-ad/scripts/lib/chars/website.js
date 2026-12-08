/* "Webi" - original website character: a tired 2009-style browser-window homepage (classic blue title bar,
   tiled background, under-construction sign, visitor counter, underlined links) that morphs into a clean
   modern mobile site. Origin = centre of the window. Call websiteDefs() once inside <defs>.
   p = { t, m, open, look:[x,y], brow, browAng, frown, eyes:'n'|'wide'|'happy', mode (0 old .. 1 new),
         sx, sy, rot, droop (0..1 sad sag), crack (0..1 broken-on-mobile), counter (visitor count) } */
(function () {
  const { f2, rr, el, circ, path, lin, rad } = window.K;
  const INK = '#1e2330';
  window.websiteDefs = () => `
    ${lin('wbTitle', [[0, '#0a246a'], [1, '#a6caf0']], 0, 0, 1, 0)}
    <pattern id="wbTile" width="40" height="40" patternUnits="userSpaceOnUse"><rect width="40" height="40" fill="#d9d2b0"/><path d="M0 0 L20 20 L40 0 M0 40 L20 20 L40 40" stroke="#c7bd92" stroke-width="2" fill="none"/><circle cx="20" cy="20" r="3" fill="#b5a978"/></pattern>
    <pattern id="wbStripe" width="30" height="30" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="30" height="30" fill="#ffd400"/><rect width="15" height="30" fill="#1a1a1a"/></pattern>
    ${lin('wbHero', [[0, '#5b5bf0'], [.6, '#7c4dff'], [1, '#21c7b7']], 0, 0, 1, 1)}
    ${lin('wbBtn', [[0, '#34e08a'], [1, '#12a860']])}
    ${rad('wbEye', [[0, '#ffffff'], [.8, '#f2f4f8'], [1, '#c9cfdc']], .4, .35, .7)}
  `;
  const lerp = (a, b, k) => a + (b - a) * k;
  window.website = function (p = {}) {
    const t = p.t || 0, k = Math.max(0, Math.min(1, p.mode || 0)), m = Math.max(0, Math.min(1, p.m || 0));
    const W = lerp(620, 420, k), H = lerp(620, 820, k), R = lerp(8, 58, k), x0 = -W / 2, y0 = -H / 2;
    const droop = p.droop || 0, crack = p.crack || 0;
    const lx = p.look?.[0] || 0, ly = p.look?.[1] || 0, open = p.eyes === 'wide' ? 1.1 : (p.open ?? 1);
    // --- old content (fades out)
    const old = k >= 1 ? '' : `<g opacity="${f2(1 - k)}">
      <rect x="${x0}" y="${y0 + 44}" width="${W}" height="${H - 44}" fill="url(#wbTile)"/>
      <text x="0" y="${y0 + 112}" text-anchor="middle" font-family="DejaVu Serif, serif" font-weight="700" font-size="44" fill="#a0141e" stroke="#ffe066" stroke-width="2" font-style="italic">Üdvözöljük!!!</text>
      <g transform="translate(${x0 + 70} ${y0 + 470}) rotate(-4)">${rr(-44, -30, 190, 64, 4, 'fill="url(#wbStripe)" stroke="#1a1a1a" stroke-width="3"')}${rr(-34, -20, 170, 44, 3, 'fill="#fff6c0"')}
        <text x="51" y="-2" text-anchor="middle" font-family="DejaVu Sans" font-weight="700" font-size="15" fill="#1a1a1a">OLDAL</text><text x="51" y="16" text-anchor="middle" font-family="DejaVu Sans" font-weight="700" font-size="15" fill="#1a1a1a">ÉPÍTÉS ALATT</text></g>
      ${['Kezdőlap', 'Rólunk', 'Galéria', 'Vendégkönyv'].map((s, i) => `<text x="${x0 + 330}" y="${y0 + 420 + i * 30}" font-family="DejaVu Serif, serif" font-size="22" fill="#1a3cff" text-decoration="underline">» ${s}</text>`).join('')}
      <g transform="translate(${x0 + 30} ${y0 + H - 92})">${rr(0, 0, 130, 34, 2, 'fill="#000"')}<text x="65" y="25" text-anchor="middle" font-family="DejaVu Sans Mono, monospace" font-weight="700" font-size="22" fill="#39ff14">${String(p.counter ?? 17).padStart(6, '0')}</text></g>
      <text x="${x0 + 18}" y="${y0 + H - 26}" font-family="DejaVu Sans" font-size="14" fill="#6b6040">Utolsó frissítés: 2009.03.14.  Legjobb 800x600 felbontásban.</text>
    </g>`;
    // --- new content (fades in)
    const neu = k <= 0 ? '' : `<g opacity="${f2(k)}">
      <rect x="${x0}" y="${y0}" width="${W}" height="${H}" rx="${R}" fill="#f7f8fc"/>
      <path d="M${x0} ${y0 + R} Q${x0} ${y0} ${x0 + R} ${y0} H${-x0 - R} Q${-x0} ${y0} ${-x0} ${y0 + R} V${y0 + 420} Q0 ${y0 + 470} ${x0} ${y0 + 420}Z" fill="url(#wbHero)"/>
      ${rr(x0 + 150, y0 + 22, 120, 12, 6, 'fill="#fff" opacity=".35"')}
      <text x="0" y="${y0 + 360}" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="34" fill="#fff">Gyorsan. Mobilon is.</text>
      <g transform="translate(0 ${y0 + 520})">${rr(-160, -42, 320, 84, 42, 'fill="url(#wbBtn)"')}${rr(-140, -34, 280, 26, 13, 'fill="#fff" opacity=".3"')}<text x="0" y="12" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="32" fill="#06331c">Ajánlatkérés</text></g>
      ${[0, 1].map(i => `<g transform="translate(${-100 + i * 200} ${y0 + 660})">${rr(-86, -66, 172, 132, 18, 'fill="#fff" stroke="#e1e5f0" stroke-width="3"')}${circ(0, -24, 22, `fill="${i ? '#21c7b7' : '#7c4dff'}" opacity=".85"`)}${rr(-56, 12, 112, 12, 6, 'fill="#dde2ee"')}${rr(-40, 32, 80, 10, 5, 'fill="#e9ecf4"')}</g>`).join('')}
      ${rr(-60, H / 2 - 26, 120, 8, 4, 'fill="#c9cfdc"')}
    </g>`;
    // --- title bar (old) / notch (new)
    const bar = `<g opacity="${f2(1 - k)}">${rr(x0, y0, W, 44, 6, 'fill="url(#wbTitle)"')}
      <text x="${x0 + 16}" y="${y0 + 30}" font-family="DejaVu Sans" font-weight="700" font-size="20" fill="#fff">Minta és Társa Bt. - Kezdőlap</text>
      ${[0, 1, 2].map(i => `${rr(-x0 - 34 - i * 32, y0 + 8, 28, 28, 3, 'fill="#d4d0c8" stroke="#404040" stroke-width="2"')}`).join('')}
      <text x="${-x0 - 20}" y="${y0 + 30}" text-anchor="middle" font-family="DejaVu Sans" font-weight="700" font-size="18" fill="#000">x</text></g>
      <g opacity="${f2(k)}">${rr(-70, y0 + 14, 140, 28, 14, 'fill="#101320"')}</g>`;
    // --- face (moves from the old header into the new hero)
    const fy = lerp(y0 + 240, y0 + 200, k), fs = lerp(1, 1.05, k);
    const eyeFill = k > .5 ? '#fff' : 'url(#wbEye)';
    const eye = s => {
      const ex = s * 80, ey = fy, id = 'wbE' + (s < 0 ? 'L' : 'R'), ry = 42, top = ey - ry + 2 * ry * (1 - Math.min(1, open)) + droop * 26;
      if (p.eyes === 'happy') return `<path d="M${ex - 34} ${ey + 8} Q${ex} ${ey - 30} ${ex + 34} ${ey + 8}" stroke="${k > .5 ? '#fff' : INK}" stroke-width="10" fill="none" stroke-linecap="round"/>`;
      return `<clipPath id="${id}"><ellipse cx="${ex}" cy="${ey}" rx="36" ry="${ry}"/></clipPath>
        ${el(ex, ey, 36, ry, `fill="${eyeFill}"`)}<g clip-path="url(#${id})">${circ(ex + lx * 12, ey + ly * 12 + 5, p.eyes === 'wide' ? 13 : 18, `fill="${INK}"`)}${circ(ex + lx * 12 + 7, ey + ly * 12 - 3, 6, 'fill="#fff"')}
          <rect x="${ex - 44}" y="${ey - 54}" width="88" height="${f2(Math.max(0, top - (ey - 54)))}" fill="${k > .5 ? '#6a55f5' : '#cfc6a0'}"/><path d="M${ex - 44} ${f2(top)} H${ex + 44}" stroke="${INK}" stroke-width="6"/></g>
        ${el(ex, ey, 36, ry, `fill="none" stroke="${INK}" stroke-width="6"`)}
        <g transform="translate(0 ${f2(-(p.brow || 0) * 14 + droop * 8)}) rotate(${f2(s * ((p.browAng || 0) * 14 - droop * 14))} ${ex} ${ey - 60})"><path d="M${ex - 30} ${ey - 58} Q${ex} ${ey - 72} ${ex + 30} ${ey - 58}" stroke="${k > .5 ? '#fff' : INK}" stroke-width="9" fill="none" stroke-linecap="round"/></g>`;
    };
    const fr = p.frown ?? 0, hw = 50, cy = fy + 92 + fr * 8, up = fy + 84, lo = cy + 6 + m * 70;
    const mouth = m < .05
      ? `<path d="M${-hw} ${f2(cy)} Q0 ${f2(up + 16 - fr * 30)} ${hw} ${f2(cy)}" stroke="${k > .5 ? '#fff' : INK}" stroke-width="8" fill="none" stroke-linecap="round"/>`
      : `<path d="M${-hw} ${f2(cy)} Q0 ${f2(up)} ${hw} ${f2(cy)} Q${hw * .7} ${f2(lo)} 0 ${f2(lo)} Q${-hw * .7} ${f2(lo)} ${-hw} ${f2(cy)}Z" fill="#4a1420" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>${el(0, f2(lo - 12), 22, 9, 'fill="#e2677a"')}`;
    // crack lines when squeezed into a phone
    const cracks = crack > 0 ? `<g stroke="#fff" stroke-width="5" opacity="${f2(crack)}" fill="none"><path d="M${x0 + 40} ${y0 + 60} l60 50 l-20 40 l70 60"/><path d="M${-x0 - 30} ${y0 + 140} l-50 40 l30 30 l-60 70"/></g>` : '';
    return `<g transform="rotate(${f2(p.rot || 0)}) scale(${f2(p.sx || 1)} ${f2(p.sy || 1)})">
      ${el(0, H / 2 + 60, W * .55, 28, 'fill="#000" opacity=".35" filter="url(#blur12)"')}
      ${rr(x0 + 10, y0 + 14, W, H, R, 'fill="#000" opacity=".35" filter="url(#blur12)"')}
      ${rr(x0 - 12 * k, y0 - 12 * k, W + 24 * k, H + 24 * k, R + 8 * k, `fill="${k > .5 ? '#101320' : 'none'}" opacity="${f2(k)}"`)}
      <clipPath id="wbClip"><rect x="${x0}" y="${y0}" width="${W}" height="${H}" rx="${R}"/></clipPath>
      <g clip-path="url(#wbClip)">${old}${neu}</g>
      ${bar}
      <g transform="translate(0 0) scale(${f2(fs)})">${eye(-1)}${eye(1)}${mouth}</g>
      ${cracks}
      ${rr(x0, y0, W, H, R, `fill="none" stroke="${k > .5 ? '#101320' : '#404040'}" stroke-width="${f2(lerp(6, 10, k))}"`)}
    </g>`;
  };
})();
