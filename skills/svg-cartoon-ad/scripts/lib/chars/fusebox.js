/* "Öreg Tábla" - original grumpy old enamel fuse-box character (1987 porcelain screw fuses).
   fuseBox(p) returns SVG markup centred on the box centre (box = 420 x 600 units).
   Light comes from the upper left. Call fuseBoxDefs() once inside <defs>.
   p = { t, open, look:[x,y], brow, browAng, m, frown, eyes:'n'|'wide'|'spiral'|'x', sweat, hairUp,
         sx, sy, rot, armL:[hx,hy], armR:[hx,hy], phone, tongue, wireSpark, cobweb, dirt } */
(function () {
  const { f2, rr, el, circ, path, lin, rad, taper, rng } = window.K;
  const INK = '#2a231b';
  window.fuseBoxDefs = () => `
    ${lin('fbBody', [[0, '#eee5cc'], [.45, '#d4c9ad'], [1, '#a39579']], 0, 0, 1, 1)}
    ${rad('fbHi', [[0, '#fffbea', .75], [1, '#fffbea', 0]], .28, .2, .55)}
    ${lin('fbAO', [[0, '#000', 0], [.7, '#000', 0], [1, '#3b2a14', .45]])}
    ${lin('fbBevel', [[0, '#fffdf2', .9], [.5, '#fffdf2', .05], [1, '#5c4c33', .6]], 0, 0, 1, 1)}
    ${lin('fbInset', [[0, '#34322c'], [1, '#141310']])}
    ${rad('fbPorc', [[0, '#ffffff'], [.6, '#e9e6dd'], [1, '#a9a498']], .38, .32, .7)}
    ${rad('fbGlass', [[0, '#fff', .9], [.5, '#cfe7ff', .25], [1, '#223', .5]], .35, .3, .7)}
    ${rad('fbEyeW', [[0, '#fffdf5'], [.75, '#f1ece0'], [1, '#c8bfae']], .42, .35, .7)}
    ${rad('fbIris', [[0, '#c9e38a'], [.5, '#6c9a3a'], [1, '#2c4515']], .45, .4, .6)}
    ${lin('fbLid', [[0, '#c7bb9f'], [1, '#b0a386']])}
    ${lin('fbRust', [[0, '#7a3b12', .75], [1, '#7a3b12', 0]])}
    ${lin('fbCable', [[0, '#55595c'], [.5, '#2d3033'], [1, '#191b1d']], 0, 0, 1, 0)}
    ${rad('fbGlove', [[0, '#ffe890'], [.55, '#f3c21f'], [1, '#b58400']], .35, .3, .75)}
    ${lin('fbBlue', [[0, '#6aa8ff'], [1, '#1f4fb0']], 0, 0, 1, 0)}
    ${lin('fbBrown', [[0, '#a0703f'], [1, '#553415']], 0, 0, 1, 0)}
    ${rad('fbCheek', [[0, '#e0705a', .45], [1, '#e0705a', 0]])}
    <clipPath id="fbBodyClip"><rect x="-210" y="-300" width="420" height="600" rx="38"/></clipPath>
  `;
  const glove = (x, y, ang, s = 1, holdPhone = false) => {
    // rubber electrician glove, palm facing viewer; ang = direction the arm points (deg)
    const ph = holdPhone ? `<g transform="rotate(${-ang + 90}) translate(-40 -150)">
        ${rr(-6, 0, 92, 168, 16, `fill="#15181a" stroke="${INK}" stroke-width="5"`)}
        ${rr(2, 12, 76, 140, 9, `fill="#0f5d33"`)}${rr(2, 12, 76, 60, 9, `fill="#1f9a57" opacity=".7"`)}
        ${circ(40, 118, 17, `fill="#3de07a"`)}<path d="M33 112 q7 -3 14 6 l-3 4 q-6-5-9-2z" fill="#0f3b21"/>
        ${rr(14, 30, 52, 7, 3, `fill="#bff5d3"`)}${rr(20, 44, 40, 6, 3, `fill="#bff5d3" opacity=".7"`)}
        <path d="M4 16 L30 16 L4 60z" fill="#fff" opacity=".18"/></g>` : '';
    return `<g transform="translate(${f2(x)} ${f2(y)}) rotate(${f2(ang - 90)}) scale(${s})">
      ${ph}
      <path d="M-26 10 L26 10 L30 -14 L-30 -14z" fill="#c99a14" stroke="${INK}" stroke-width="5" stroke-linejoin="round"/>
      <path d="M-34 -10 C-44 -44 -38 -78 -22 -92 C-14 -104 -2 -100 0 -92 C4 -108 20 -108 24 -92 C34 -96 44 -86 40 -70 C48 -60 46 -30 36 -10 Z" fill="url(#fbGlove)" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
      <path d="M-34 -30 C-58 -34 -66 -52 -54 -60 C-44 -64 -36 -52 -30 -44" fill="url(#fbGlove)" stroke="${INK}" stroke-width="6" stroke-linecap="round"/>
      <path d="M-18 -84 C-26 -70 -28 -50 -24 -30" stroke="#fff6c8" stroke-width="7" fill="none" stroke-linecap="round" opacity=".7"/>
      <path d="M0 -92 L2 -70 M24 -92 L22 -72" stroke="#9c7300" stroke-width="3" fill="none" opacity=".6"/>
    </g>`;
  };
  const arm = (sx, sy, hx, hy, side, holdPhone) => {
    // cable arm with a soft elbow sag
    const mx = (sx + hx) / 2 + side * 40, my = (sy + hy) / 2 + 60;
    const ang = Math.atan2(hy - my, hx - mx) * 180 / Math.PI + 90;
    return `<path d="M${sx} ${sy} Q${f2(mx)} ${f2(my)} ${f2(hx)} ${f2(hy)}" stroke="${INK}" stroke-width="30" fill="none" stroke-linecap="round"/>
      <path d="M${sx} ${sy} Q${f2(mx)} ${f2(my)} ${f2(hx)} ${f2(hy)}" stroke="url(#fbCable)" stroke-width="20" fill="none" stroke-linecap="round"/>
      <path d="M${sx} ${sy - 4} Q${f2(mx)} ${f2(my - 6)} ${f2(hx)} ${f2(hy - 4)}" stroke="#9aa0a4" stroke-width="4" fill="none" stroke-linecap="round" opacity=".5"/>
      ${glove(hx, hy, ang, 1, holdPhone)}`;
  };
  const eye = (side, ex, ey, p) => {
    const rx = 56, ry = 62, id = 'fbE' + side, open = p.eyes === 'wide' ? 1.05 : (p.open ?? 1) * .74;
    const lidY = ey - ry - 4 + (2 * ry + 8) * (1 - Math.min(1, open)), lx = p.look?.[0] || 0, ly = p.look?.[1] || 0;
    let pupil;
    if (p.eyes === 'spiral') {
      let d = ''; for (let a = 0; a < 18; a++) { const ang = a * .7 + (p.t || 0) * .012, r = 3 + a * 2.6; d += (a ? 'L' : 'M') + f2(ex + Math.cos(ang) * r) + ' ' + f2(ey + Math.sin(ang) * r); }
      pupil = `<path d="${d}" stroke="#3a2f22" stroke-width="7" fill="none" stroke-linecap="round"/>`;
    } else if (p.eyes === 'x') {
      pupil = `<path d="M${ex - 26} ${ey - 26} L${ex + 26} ${ey + 26} M${ex + 26} ${ey - 26} L${ex - 26} ${ey + 26}" stroke="#3a2f22" stroke-width="12" stroke-linecap="round"/>`;
    } else {
      const ix = ex + lx * 20, iy = ey + ly * 16 + 6, ir = p.eyes === 'wide' ? 22 : 28;
      pupil = `${circ(ix, iy, ir, 'fill="url(#fbIris)"')}${circ(ix, iy, ir, `fill="none" stroke="#1d2a0e" stroke-width="3" opacity=".6"`)}
        ${circ(ix, iy, ir * .46, 'fill="#120d06"')}${circ(ix + 9, iy - 10, 8, 'fill="#fff"')}${circ(ix - 8, iy + 9, 3.5, 'fill="#fff" opacity=".8"')}`;
    }
    const lidCurve = side === 'L' ? -6 : 6, ang = (p.browAng || 0) * (side === 'L' ? 1 : -1) * .35;
    return `<clipPath id="${id}"><ellipse cx="${ex}" cy="${ey}" rx="${rx}" ry="${ry}"/></clipPath>
      ${path(`M${ex - rx - 10} ${ey + ry - 6} Q${ex} ${ey + ry + 34} ${ex + rx + 10} ${ey + ry - 6}`, `stroke="#8a6d5f" stroke-width="5" fill="none" opacity=".45"`)}
      ${path(`M${ex - rx + 4} ${ey + ry + 2} Q${ex} ${ey + ry + 22} ${ex + rx - 4} ${ey + ry + 2}`, `stroke="#7d5f63" stroke-width="10" fill="none" opacity=".25" filter="url(#blur3)"`)}
      ${el(ex + 4, ey + 8, rx + 4, ry + 4, `fill="#3b2a14" opacity=".3" filter="url(#blur6)"`)}
      <g clip-path="url(#${id})">
        ${el(ex, ey, rx, ry, 'fill="url(#fbEyeW)"')}
        ${path(`M${ex - rx} ${ey + 20} Q${ex - 20} ${ey + 34} ${ex - 34} ${ey + 52}`, `stroke="#d9a0a0" stroke-width="2" fill="none" opacity=".6"`)}
        ${pupil}
        <g transform="rotate(${f2(ang * 40)} ${ex} ${ey})">
          ${rr(ex - rx - 10, ey - ry - 60, 2 * rx + 20, lidY - (ey - ry - 60), 0, 'fill="url(#fbLid)"')}
          ${path(`M${ex - rx - 10} ${f2(lidY)} Q${ex + lidCurve} ${f2(lidY + 14)} ${ex + rx + 10} ${f2(lidY)}`, `stroke="${INK}" stroke-width="7" fill="url(#fbLid)"`)}
          ${path(`M${ex - rx} ${f2(lidY - 10)} Q${ex} ${f2(lidY)} ${ex + rx} ${f2(lidY - 10)}`, `stroke="#fff6dc" stroke-width="3" fill="none" opacity=".5"`)}
        </g>
        ${el(ex, ey + ry + 6, rx, 16, 'fill="url(#fbLid)" opacity=".9"')}
      </g>
      ${el(ex, ey, rx, ry, `fill="none" stroke="${INK}" stroke-width="7"`)}`;
  };
  const brow = (side, bx, by, p) => {
    const s = side === 'L' ? -1 : 1, raise = (p.brow || 0) * 26, a = (p.browAng || 0) * 14 * -s;
    const r = rng(side === 'L' ? 11 : 12); let hair = '';
    for (let i = 0; i < 9; i++) {
      const u = i / 8, x = bx - 58 + u * 116, y = by - Math.sin(u * Math.PI) * 16 + (r() - .5) * 6, len = 26 + r() * 20;
      hair += taper(x - s * 4, y + 10, x + (r() - .5) * 10, y - len * .4, x + s * 10 + (r() - .5) * 18, y - len * .75, 12 + r() * 6, i % 3 ? '#e9e6df' : '#bfb8ab');
    }
    return `<g transform="translate(0 ${f2(-raise)}) rotate(${f2(a)} ${bx} ${by})">
      ${path(`M${bx - 62} ${by + 12} Q${bx} ${by - 30} ${bx + 62} ${by + 12} Q${bx} ${by - 6} ${bx - 62} ${by + 12}z`, `fill="#8f887b" stroke="${INK}" stroke-width="4"`)}${hair}</g>`;
  };
  const mouth = (p) => {
    const m = Math.max(0, Math.min(1, p.m || 0)), fr = p.frown ?? .6, hw = 92 * (1 - m * .12), cy = -40 + fr * 22;
    const up = -48 - fr * 8 - m * 6, lo = cy + 10 + m * 130;
    if (m < .04) {
      return `${path(`M${-hw} ${f2(cy)} C${-hw * .45} ${f2(up + 4)} ${hw * .45} ${f2(up + 4)} ${hw} ${f2(cy)}`, `stroke="${INK}" stroke-width="9" fill="none" stroke-linecap="round"`)}
        ${path(`M${-hw * .5} ${f2(up + 30)} Q0 ${f2(up + 40)} ${hw * .5} ${f2(up + 30)}`, `stroke="#8a6d52" stroke-width="5" fill="none" opacity=".45" stroke-linecap="round"`)}`;
    }
    const d = `M${f2(-hw)} ${f2(cy)} C${f2(-hw * .45)} ${f2(up)} ${f2(hw * .45)} ${f2(up)} ${f2(hw)} ${f2(cy)} C${f2(hw * .7)} ${f2(lo)} ${f2(-hw * .7)} ${f2(lo)} ${f2(-hw)} ${f2(cy)}Z`;
    const tongue = (p.tongue || 0);
    return `<clipPath id="fbMouth"><path d="${d}"/></clipPath>
      <path d="${d}" fill="#4a1010"/>
      <g clip-path="url(#fbMouth)">
        ${el(0, f2(lo - 20 + tongue * 40), 60, 40, 'fill="#c9474b"')}${el(-12, f2(lo - 30 + tongue * 40), 20, 8, 'fill="#e57b7b" opacity=".7"')}
        ${rr(-hw, up - 10, hw * .52, 44, 6, 'fill="#f3ecd6" stroke="#b9ad90" stroke-width="3"')}${rr(-hw * .42, up - 10, hw * .5, 42, 6, 'fill="#f3ecd6" stroke="#b9ad90" stroke-width="3"')}
        ${rr(hw * .3, up - 10, hw * .7, 40, 6, 'fill="#e8dfbe" stroke="#b9ad90" stroke-width="3"')}
        ${el(0, f2(up - 8), hw, 22, 'fill="#000" opacity=".25" filter="url(#blur3)"')}
      </g>
      <path d="${d}" fill="none" stroke="${INK}" stroke-width="8" stroke-linejoin="round"/>
      ${path(`M${f2(-hw * .5)} ${f2(lo * .8 + cy * .2 + 12)} Q0 ${f2(lo + 14)} ${f2(hw * .5)} ${f2(lo * .8 + cy * .2 + 12)}`, `stroke="#fff4d8" stroke-width="4" fill="none" opacity=".35"`)}`;
  };
  const fuse = (x, y, dot) => `${circ(x, y, 44, 'fill="#0d0c0a"')}${circ(x, y, 40, 'fill="#3a3730" stroke="#58544a" stroke-width="3"')}
    ${circ(x + 3, y + 5, 33, 'fill="#000" opacity=".5" filter="url(#blur3)"')}${circ(x, y, 32, 'fill="url(#fbPorc)" stroke="#6e695c" stroke-width="3"')}
    ${[0, 60, 120, 180, 240, 300].map(a => { const r = a * Math.PI / 180; return `<line x1="${f2(x + Math.cos(r) * 24)}" y1="${f2(y + Math.sin(r) * 24)}" x2="${f2(x + Math.cos(r) * 31)}" y2="${f2(y + Math.sin(r) * 31)}" stroke="#b8b2a3" stroke-width="3"/>`; }).join('')}
    ${circ(x, y, 13, `fill="${dot}"`)}${circ(x, y, 13, 'fill="url(#fbGlass)"')}${circ(x - 11, y - 12, 7, 'fill="#fff" opacity=".85"')}`;

  window.fuseBox = function (p = {}) {
    const t = p.t || 0, sx = p.sx || 1, sy = p.sy || 1;
    const hairUp = p.hairUp || 0, sway = Math.sin(t * .0021) * 6 * (1 - hairUp);
    const hair = `
      ${path(`M-18 -296 C${-30 + sway} ${-360 - hairUp * 60} ${-80 + sway * 2} ${-360 - hairUp * 90} ${-66 + sway * 2} ${-410 - hairUp * 110} C${-58 + sway} ${-440 - hairUp * 110} ${-20 + sway} ${-430 - hairUp * 100} ${-34 + sway} ${-400 - hairUp * 100}`, `stroke="${INK}" stroke-width="22" fill="none" stroke-linecap="round"`)}
      ${path(`M-18 -296 C${-30 + sway} ${-360 - hairUp * 60} ${-80 + sway * 2} ${-360 - hairUp * 90} ${-66 + sway * 2} ${-410 - hairUp * 110} C${-58 + sway} ${-440 - hairUp * 110} ${-20 + sway} ${-430 - hairUp * 100} ${-34 + sway} ${-400 - hairUp * 100}`, `stroke="url(#fbBlue)" stroke-width="13" fill="none" stroke-linecap="round"`)}
      ${path(`M18 -296 C${30 - sway} ${-350 - hairUp * 80} ${70 - sway} ${-370 - hairUp * 90} ${56 - sway} ${-392 - hairUp * 120}`, `stroke="${INK}" stroke-width="22" fill="none" stroke-linecap="round"`)}
      ${path(`M18 -296 C${30 - sway} ${-350 - hairUp * 80} ${70 - sway} ${-370 - hairUp * 90} ${56 - sway} ${-392 - hairUp * 120}`, `stroke="url(#fbBrown)" stroke-width="13" fill="none" stroke-linecap="round"`)}
      ${[[-34 + sway, -400 - hairUp * 100], [56 - sway, -392 - hairUp * 120]].map(([x, y]) => [-.5, 0, .5].map(a => `<line x1="${f2(x)}" y1="${f2(y)}" x2="${f2(x + Math.sin(a) * 18)}" y2="${f2(y - Math.cos(a) * 18)}" stroke="#d98a3a" stroke-width="4" stroke-linecap="round"/>`).join('')).join('')}
      ${rr(-46, -312, 92, 26, 12, `fill="#1b1a17" stroke="${INK}" stroke-width="4"`)}`;
    const aL = p.armL || [-300, 170], aR = p.armR || [300, 170];
    const wireEnd = [182 + Math.sin(t * .0017) * 10, 460 + Math.sin(t * .0023) * 6];
    const wire = `
      ${path(`M150 296 C160 360 ${wireEnd[0] - 40} 380 ${f2(wireEnd[0])} ${f2(wireEnd[1])}`, `stroke="${INK}" stroke-width="20" fill="none" stroke-linecap="round"`)}
      ${path(`M150 296 C160 360 ${wireEnd[0] - 40} 380 ${f2(wireEnd[0])} ${f2(wireEnd[1])}`, `stroke="url(#fbBlue)" stroke-width="12" fill="none" stroke-linecap="round"`)}
      ${[-.6, -.2, .2, .6].map(a => `<line x1="${f2(wireEnd[0])}" y1="${f2(wireEnd[1])}" x2="${f2(wireEnd[0] + Math.sin(a) * 22)}" y2="${f2(wireEnd[1] + Math.cos(a) * 22)}" stroke="#e39a45" stroke-width="4" stroke-linecap="round"/>`).join('')}
      ${p.wireSpark != null ? window.K.spark(t, p.wireSpark, wireEnd[0], wireEnd[1] + 20, .7) : ''}`;
    const r = rng(21); let scratches = '';
    for (let i = 0; i < 14; i++) { const x = -190 + r() * 380, y = -280 + r() * 560, l = 14 + r() * 40, a = r() * 3; scratches += `<line x1="${f2(x)}" y1="${f2(y)}" x2="${f2(x + Math.cos(a) * l)}" y2="${f2(y + Math.sin(a) * l)}" stroke="${i % 2 ? '#fffaf0' : '#6d5f47'}" stroke-width="${f2(1 + r() * 1.5)}" opacity=".45"/>`; }
    const cob = (p.cobweb ?? 1) ? (() => { const s = Math.sin(t * .0016) * 3; return `<g opacity=".5" stroke="#e8e8e8" stroke-width="1.6" fill="none">
      <path d="M-206 ${-190 + s} L-150 -296 M-206 ${-230 + s} L-180 -296 M-206 -296 L${-150 + s} ${-230 + s}"/>
      <path d="M-206 ${-250 + s} Q-190 ${-252 + s} -186 -296 M-206 ${-220 + s} Q-176 ${-228 + s} -168 -296 M-206 ${-200 + s} Q-166 ${-205 + s} -156 -296"/></g>`; })() : '';
    const body = `
      <rect x="-204" y="-292" width="420" height="600" rx="38" fill="${INK}"/>
      <rect x="-210" y="-300" width="420" height="600" rx="38" fill="url(#fbBody)"/>
      <g clip-path="url(#fbBodyClip)">
        <rect x="-210" y="-300" width="420" height="600" fill="url(#fbHi)"/>
        <rect x="-210" y="-300" width="420" height="600" filter="url(#speckle)" opacity=".10"/>
        <rect x="-210" y="-300" width="420" height="600" filter="url(#plaster)" opacity=".35"/>
        ${scratches}
        ${path('M-176 -262 q-4 40 2 90 q4 20 -4 40', 'stroke="url(#fbRust)" stroke-width="12" fill="none" stroke-linecap="round" opacity=".55"')}
        ${path('M176 -262 q4 30 -2 70', 'stroke="url(#fbRust)" stroke-width="10" fill="none" stroke-linecap="round" opacity=".5"')}
        ${path('M-176 268 q-6 14 -2 30', 'stroke="#7a3b12" stroke-width="10" fill="none" stroke-linecap="round" opacity=".35"')}
        ${el(-120, 140, 36, 22, 'fill="#8e8066" opacity=".35" filter="url(#blur6)"')}${el(-126, 133, 30, 14, 'fill="#fffbe8" opacity=".35" filter="url(#blur3)"')}
        <rect x="-210" y="-300" width="420" height="600" fill="url(#fbAO)"/>
      </g>
      <rect x="-203" y="-293" width="406" height="586" rx="33" fill="none" stroke="url(#fbBevel)" stroke-width="9"/>
      <rect x="-210" y="-300" width="420" height="600" rx="38" fill="none" stroke="${INK}" stroke-width="7"/>
      ${[[-176, -266], [176, -266], [-176, 266], [176, 266]].map(([x, y]) => `${circ(x, y, 11, `fill="#8e8672" stroke="${INK}" stroke-width="3"`)}<line x1="${x - 7}" y1="${y - 3}" x2="${x + 7}" y2="${y + 3}" stroke="${INK}" stroke-width="3"/>`).join('')}
      ${rr(-214, -170, 16, 70, 6, `fill="#8d8470" stroke="${INK}" stroke-width="4"`)}${rr(-214, 140, 16, 70, 6, `fill="#8d8470" stroke="${INK}" stroke-width="4"`)}
      ${cob}`;
    const inset = `
      ${rr(-176, 34, 352, 238, 22, `fill="url(#fbInset)" stroke="${INK}" stroke-width="6"`)}
      ${rr(-172, 38, 344, 20, 16, 'fill="#000" opacity=".45" filter="url(#blur3)"')}
      ${fuse(-110, 100, '#d8412f')}${fuse(0, 100, '#8a8a8a')}${fuse(110, 100, '#3a7bd5')}
      ${fuse(-110, 206, '#d8a52f')}${fuse(0, 206, '#d8412f')}${fuse(110, 206, '#3f9a4b')}
      ${rr(-172, 262, 344, 8, 4, 'fill="#fff" opacity=".08"')}`;
    const sticker = `<g transform="translate(150 -44) rotate(11)">
      ${rr(-38, -20, 76, 42, 4, 'fill="#000" opacity=".25" filter="url(#blur3)"')}
      ${rr(-40, -22, 78, 42, 4, `fill="#efe3c0" stroke="#9b8a62" stroke-width="2"`)}
      <text x="0" y="-5" text-anchor="middle" font-family="Poppins" font-weight="700" font-size="11" fill="#7a2a1a">ELLENŐRIZVE</text>
      <text x="0" y="15" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="19" fill="#2a231b">1987</text>
      <path d="M38 -22 L38 -4 L22 -22z" fill="#d6c79e"/><path d="M38 -4 L22 -22 L30 -4z" fill="#000" opacity=".15"/></g>`;
    const face = `
      ${el(-156, -60, 44, 28, 'fill="url(#fbCheek)"')}${el(156, -58, 40, 26, 'fill="url(#fbCheek)" opacity=".7"')}
      ${eye('L', -92, -160, p)}${eye('R', 92, -160, p)}
      ${brow('L', -94, -246, p)}${brow('R', 94, -246, p)}
      ${path('M-6 -110 Q-18 -80 -4 -70 Q8 -66 14 -74', `stroke="#8a7457" stroke-width="5" fill="none" opacity=".55" stroke-linecap="round"`)}
      <g transform="translate(0 ${f2(-24)})">${mouth(p)}</g>`;
    const sweat = p.sweat ? `<g opacity="${f2(p.sweat)}" transform="translate(196 ${f2(-210 + (t % 900) / 900 * 60)})">
      <path d="M0 -26 C10 -8 16 4 16 12 C16 24 -16 24 -16 12 C-16 4 -10 -8 0 -26z" fill="#bfe6ff" stroke="#4d8fc4" stroke-width="3"/><ellipse cx="-5" cy="8" rx="4" ry="6" fill="#fff"/></g>` : '';
    const armsBack = `${arm(-196, 60, aL[0], aL[1], -1, false)}`;
    const armsFront = `${arm(196, 60, aR[0], aR[1], 1, !!p.phone)}`;
    return `<g transform="rotate(${f2(p.rot || 0)} 0 300) translate(0 300) scale(${f2(sx)} ${f2(sy)}) translate(0 -300)">
      ${wire}${armsBack}${hair}${body}${inset}${sticker}${face}${sweat}${armsFront}</g>`;
  };
})();
