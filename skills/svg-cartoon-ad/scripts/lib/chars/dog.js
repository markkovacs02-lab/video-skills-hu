/* "Morzsa" - original scruffy mixed-breed dog mascot (tan coat, dark eye patch, floppy ears, red collar).
   dog(p) returns SVG markup; origin = ground point between the front paws, sitting height ~760 units.
   Call dogDefs() once inside <defs>. Light from upper left, rim light upper edges.
   p = { t, m (jaw 0..1), open (0..1), look:[x,y], brow (-1..1), ear (0 relaxed .. 1 perked, -1 droopy),
         tail (wag speed 0..1), shiver (0..1), tongue (0..1), happy (0..1 closed-eye smile), sx, sy, rot, tilt (head deg) } */
(function () {
  const { f2, rr, el, circ, path, lin, rad, taper, rng } = window.K;
  const INK = '#3a2213';
  window.dogDefs = () => `
    ${rad('dgFur', [[0, '#f0bb73'], [.55, '#d8924a'], [1, '#a9612a']], .35, .28, .8)}
    ${rad('dgHead', [[0, '#f5c483'], [.6, '#dc9a52'], [1, '#aa652c']], .38, .3, .75)}
    ${rad('dgCream', [[0, '#fff6e6'], [.7, '#f4dfbd'], [1, '#d9b98b']], .4, .3, .75)}
    ${rad('dgEar', [[0, '#9b5a28'], [1, '#5e3314']], .3, .2, .9)}
    ${rad('dgPatch', [[0, '#8e4f22'], [1, '#6a3715']], .5, .5, .6)}
    ${rad('dgEye', [[0, '#8a5a2e'], [.55, '#4a2a12'], [1, '#1c0e05']], .4, .35, .7)}
    ${rad('dgNose', [[0, '#5b4a44'], [.4, '#231a17'], [1, '#0a0605']], .35, .25, .8)}
    ${lin('dgCollar', [[0, '#e8493a'], [1, '#9a1f16']])}
    ${rad('dgTag', [[0, '#fff3b0'], [.5, '#f0c23a'], [1, '#9c7410']], .35, .3, .7)}
    ${lin('dgShade', [[0, '#000', 0], [.55, '#000', 0], [1, '#3b1a05', .45]])}
  `;
  // fluffy edge: tapered fur strokes along a list of [x,y,nx,ny] points
  const fluff = (pts, len, w, col, seed) => { const r = rng(seed); return pts.map(([x, y, nx, ny]) => { const l = len * (.7 + r() * .6), j = (r() - .5) * .6; return taper(x - ny * w * .3, y + nx * w * .3, x + (nx + j * ny) * l * .5, y + (ny - j * nx) * l * .5, x + (nx + j * ny) * l, y + (ny - j * nx) * l, w, col); }).join(''); };
  const arc = (cx, cy, rx, ry, a0, a1, n) => Array.from({ length: n }, (_, i) => { const a = a0 + (a1 - a0) * i / (n - 1); return [cx + Math.cos(a) * rx, cy + Math.sin(a) * ry, Math.cos(a), Math.sin(a)]; });

  window.dog = function (p = {}) {
    const t = p.t || 0, m = Math.max(0, Math.min(1, p.m || 0)), sh = (p.shiver || 0);
    const shx = sh ? Math.sin(t * .09) * 5 * sh : 0;
    const wag = Math.sin(t * .02 * (0.5 + (p.tail ?? .5))) * 22 * (p.tail ?? .5);
    const ear = p.ear ?? 0, tilt = p.tilt || 0, open = p.open ?? 1, happy = p.happy || 0;
    const lx = (p.look?.[0] || 0), ly = (p.look?.[1] || 0), brow = p.brow || 0;
    // --- tail
    const tail = `<g transform="translate(150 -90) rotate(${f2(-20 + wag)})">
      <path d="M0 0 C60 -20 110 -90 96 -190 C92 -220 70 -226 64 -200 C66 -120 30 -60 -10 -30Z" fill="url(#dgFur)" stroke="${INK}" stroke-width="7" stroke-linejoin="round"/>
      <path d="M96 -190 C92 -220 70 -226 64 -200 C66 -170 76 -160 90 -165Z" fill="#fff1dc"/>
      ${fluff(arc(80, -150, 30, 70, -2.4, .3, 6), 22, 10, '#e3a45e', 3)}</g>`;
    // --- body (seated pear) + haunches
    const body = `
      ${el(0, 4, 250, 34, 'fill="#000" opacity=".35" filter="url(#blur12)"')}
      <path d="M-150 -360 C-230 -300 -250 -150 -235 -40 C-230 0 -180 8 -120 6 L120 6 C180 8 230 0 235 -40 C250 -150 230 -300 150 -360 Z" fill="url(#dgFur)" stroke="${INK}" stroke-width="8" stroke-linejoin="round"/>
      ${fluff(arc(0, -200, 238, 200, -2.9, -1.9, 7), 26, 12, '#dc9a52', 11)}${fluff(arc(0, -200, 238, 200, -1.2, -.2, 7), 26, 12, '#c47e3c', 12)}
      ${el(-190, -70, 80, 88, `fill="url(#dgFur)" stroke="${INK}" stroke-width="7"`)}${el(190, -70, 80, 88, `fill="url(#dgFur)" stroke="${INK}" stroke-width="7"`)}
      ${el(-205, -8, 64, 26, `fill="url(#dgCream)" stroke="${INK}" stroke-width="6"`)}${el(205, -8, 64, 26, `fill="url(#dgCream)" stroke="${INK}" stroke-width="6"`)}
      <path d="M-150 -360 C-230 -300 -250 -150 -235 -40 C-230 0 -180 8 -120 6 L120 6 C180 8 230 0 235 -40 C250 -150 230 -300 150 -360 Z" fill="url(#dgShade)"/>
      <path d="M-120 -330 C-190 -270 -205 -170 -200 -90" stroke="#ffe0b0" stroke-width="8" fill="none" opacity=".5" stroke-linecap="round"/>`;
    // --- chest bib + front legs + paws
    const chest = `
      <path d="M-120 -380 C-150 -250 -110 -120 0 -110 C110 -120 150 -250 120 -380 Z" fill="url(#dgCream)"/>
      ${fluff(arc(0, -250, 115, 140, .35, 2.8, 11), 24, 11, '#f7e6c8', 21)}
      ${[-1, 1].map(s => `
        <path d="M${s * 46} -290 C${s * 128} -280 ${s * 140} -150 ${s * 126} -16 L${s * 64} -16 C${s * 62} -100 ${s * 56} -200 ${s * 46} -290 Z" fill="url(#dgFur)" stroke="${INK}" stroke-width="7" stroke-linejoin="round"/>
        <path d="M${s * 46} -290 C${s * 128} -280 ${s * 140} -150 ${s * 126} -16 L${s * 64} -16 C${s * 62} -100 ${s * 56} -200 ${s * 46} -290 Z" fill="url(#dgShade)"/>
        <path d="M${s * 70} -262 C${s * 100} -220 ${s * 104} -140 ${s * 100} -40" stroke="#ffe0b0" stroke-width="6" fill="none" opacity="${s < 0 ? .55 : .2}" stroke-linecap="round"/>
        ${fluff([[s * 128, -200, s, 0], [s * 132, -150, s, .1], [s * 130, -100, s, .1]], 18, 9, '#c47e3c', 50 + s)}
        <path d="M${s * 30} -8 C${s * 30} -52 ${s * 52} -56 ${s * 70} -44 C${s * 80} -60 ${s * 104} -60 ${s * 112} -44 C${s * 130} -58 ${s * 158} -48 ${s * 158} -10 C${s * 158} 12 ${s * 30} 14 ${s * 30} -8Z" fill="url(#dgCream)" stroke="${INK}" stroke-width="7" stroke-linejoin="round"/>
        <path d="M${s * 70} -44 v20 M${s * 112} -44 v20" stroke="${INK}" stroke-width="5" stroke-linecap="round" opacity=".6"/>`).join('')}`;
    // --- collar
    const collar = `
      <path d="M-150 -400 C-100 -360 100 -360 150 -400 L146 -366 C96 -326 -96 -326 -146 -366 Z" fill="url(#dgCollar)" stroke="${INK}" stroke-width="7" stroke-linejoin="round"/>
      <path d="M-130 -388 C-80 -356 80 -356 130 -388" stroke="#ff8a7a" stroke-width="5" fill="none" opacity=".6"/>
      <g transform="translate(0 -330) rotate(${f2(Math.sin(t * .006) * 8 + shx)})"><path d="M0 -14 v12" stroke="#9c7410" stroke-width="5"/>
        ${circ(0, 26, 30, `fill="url(#dgTag)" stroke="#6b4e08" stroke-width="5"`)}<text x="0" y="37" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="30" fill="#6b4e08">S</text>${el(-10, 14, 8, 5, 'fill="#fff" opacity=".7"')}</g>`;
    // --- head
    const HX = 0, HY = -560;
    const earL = `<g transform="translate(-150 -650) rotate(${f2(18 + ear * 14 + Math.sin(t * .004) * 3 + shx)})">
      <path d="M0 0 C-70 10 -110 100 -100 210 C-96 250 -50 262 -30 230 C-10 170 20 80 40 20 Z" fill="url(#dgEar)" stroke="${INK}" stroke-width="8" stroke-linejoin="round"/>
      <path d="M-10 30 C-60 60 -80 140 -74 200" stroke="#b77a45" stroke-width="7" fill="none" opacity=".6" stroke-linecap="round"/>
      ${fluff(arc(-70, 200, 40, 40, 1.2, 2.6, 4), 20, 10, '#6a3a18', 31)}</g>`;
    const earR = `<g transform="translate(150 -650) scale(-1 1) rotate(${f2(18 + ear * 14 + Math.sin(t * .004 + 1) * 3 - shx)})">
      <path d="M0 0 C-70 10 -110 100 -100 210 C-96 250 -50 262 -30 230 C-10 170 20 80 40 20 Z" fill="url(#dgEar)" stroke="${INK}" stroke-width="8" stroke-linejoin="round"/>
      ${fluff(arc(-70, 200, 40, 40, 1.2, 2.6, 4), 20, 10, '#5a2f12', 32)}</g>`;
    const eye = (s, ex, ey) => {
      const lidO = Math.max(0, Math.min(1, open)) * (1 - happy);
      const id = 'dgE' + (s < 0 ? 'L' : 'R');
      if (happy > .5) return `<path d="M${ex - 40} ${ey + 6} Q${ex} ${ey - 30} ${ex + 40} ${ey + 6}" stroke="${INK}" stroke-width="10" fill="none" stroke-linecap="round"/>`;
      const top = ey - 44 + 88 * (1 - lidO);
      return `<clipPath id="${id}"><ellipse cx="${ex}" cy="${ey}" rx="40" ry="46"/></clipPath>
        ${el(ex, ey, 40, 46, 'fill="#fffaf2"')}
        <g clip-path="url(#${id})">
          ${circ(ex + lx * 12, ey + ly * 12 + 4, 32, 'fill="url(#dgEye)"')}${circ(ex + lx * 12, ey + ly * 12 + 4, 14, 'fill="#0b0503"')}
          ${circ(ex + lx * 12 + 12, ey + ly * 12 - 10, 11, 'fill="#fff"')}${circ(ex + lx * 12 - 10, ey + ly * 12 + 16, 5, 'fill="#fff" opacity=".85"')}
          <rect x="${ex - 50}" y="${ey - 60}" width="100" height="${f2(top - (ey - 60))}" fill="${s < 0 ? '#7a4119' : '#d38e48'}"/>
          <path d="M${ex - 46} ${f2(top)} Q${ex} ${f2(top + 10)} ${ex + 46} ${f2(top)}" stroke="${INK}" stroke-width="7" fill="none"/>
        </g>
        ${el(ex, ey, 40, 46, `fill="none" stroke="${INK}" stroke-width="7"`)}`;
    };
    const browD = (s, bx, by) => `<g transform="translate(0 ${f2(-brow * 18)}) rotate(${f2(-s * brow * 10)} ${bx} ${by})">${el(bx, by, 24, 12, 'fill="#fbe3bb" stroke="' + INK + '" stroke-width="4"')}</g>`;
    const jaw = 20 + m * 90;
    const muzzle = `
      <path d="M-120 -500 C-130 -430 -70 -${f2(400 - jaw * .4)} 0 -${f2(400 - jaw * .4)} C70 -${f2(400 - jaw * .4)} 130 -430 120 -500 C90 -540 -90 -540 -120 -500Z" fill="url(#dgCream)" stroke="${INK}" stroke-width="7"/>
      ${m > .05 ? `<path d="M-70 -462 C-40 -452 40 -452 70 -462 C60 -${f2(452 - jaw)} 20 -${f2(440 - jaw)} 0 -${f2(440 - jaw)} C-20 -${f2(440 - jaw)} -60 -${f2(452 - jaw)} -70 -462Z" fill="#5a1414" stroke="${INK}" stroke-width="6"/>
        ${el(0, f2(-452 + jaw * .8 + (p.tongue || 0) * 30), 34, 22 + (p.tongue || 0) * 18, 'fill="#e86a78" stroke="' + INK + '" stroke-width="5"')}` : ''}
      <path d="M-90 -470 C-60 -440 -20 -450 0 -470 C20 -450 60 -440 90 -470" stroke="${INK}" stroke-width="7" fill="none" stroke-linecap="round"/>
      <path d="M0 -500 V-470" stroke="${INK}" stroke-width="6"/>
      ${[[-70, -490], [-86, -478], [-60, -476], [70, -490], [86, -478], [60, -476]].map(([x, y]) => circ(x, y, 3.5, `fill="${INK}" opacity=".55"`)).join('')}
      <path d="M-44 -530 C-46 -560 46 -560 44 -530 C40 -506 14 -498 0 -498 C-14 -498 -40 -506 -44 -530Z" fill="url(#dgNose)" stroke="${INK}" stroke-width="5"/>
      ${el(-16, -540, 14, 7, 'fill="#fff" opacity=".75"')}${el(12, -546, 5, 3, 'fill="#fff" opacity=".5"')}`;
    const head = `<g transform="rotate(${f2(tilt + shx * .3)} 0 -420)">
      ${earL}
      <path d="M-195 -560 C-200 -690 -110 -740 0 -740 C110 -740 200 -690 195 -560 C195 -470 120 -420 0 -420 C-120 -420 -195 -470 -195 -560Z" fill="url(#dgHead)" stroke="${INK}" stroke-width="8"/>
      ${fluff(arc(0, -560, 196, 160, -2.7, -.45, 11), 26, 12, '#e5a664', 41)}
      ${fluff([[-190, -520, -1, .3], [-186, -490, -.9, .5], [-176, -462, -.8, .6], [190, -520, 1, .3], [186, -490, .9, .5], [176, -462, .8, .6]], 30, 13, '#d69450', 42)}
      <path d="M-40 -730 C-10 -770 20 -770 30 -732 C10 -752 -10 -752 -40 -730Z" fill="#d38e48" stroke="${INK}" stroke-width="5"/>
      <path d="M-160 -600 C-150 -680 -30 -690 -20 -610 C-12 -540 -80 -520 -120 -530 C-150 -540 -165 -570 -160 -600Z" fill="url(#dgPatch)" opacity=".92"/>
      <path d="M-140 -680 C-100 -720 -20 -730 30 -720" stroke="#fff0d0" stroke-width="7" fill="none" opacity=".55" stroke-linecap="round"/>
      ${eye(-1, -78, -600)}${eye(1, 78, -600)}${browD(-1, -84, -672)}${browD(1, 84, -672)}
      ${muzzle}
      ${earR}</g>`;
    const shiverLines = sh > .3 ? [[-280, -600], [280, -560], [-300, -300], [300, -260]].map(([x, y], i) => `<path d="M${x} ${y} q${x < 0 ? -20 : 20} 14 0 28 q${x < 0 ? -20 : 20} 14 0 28" stroke="#bfe6ff" stroke-width="6" fill="none" stroke-linecap="round" opacity="${f2(.6 + .4 * Math.sin(t * .05 + i))}"/>`).join('') : '';
    return `<g transform="translate(${f2(shx)} 0) rotate(${f2(p.rot || 0)}) scale(${f2(p.sx || 1)} ${f2(p.sy || 1)})">${tail}${body}${chest}${collar}${head}${shiverLines}</g>`;
  };
})();
