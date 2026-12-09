/* Geanimeerde stokfiguren per oefening. De houdingen komen uit figures-data.js (gegenereerd door
   tools/figures_gen.py). Ledematen aan de verre kant zijn half doorzichtig voor diepte.
   Bestaat static/media/<oefening>.mp4, dan toont de app die video in plaats van de figuur. */
(function () {
  const DATA = window.FIGURE_DATA || {};

  function render(key, opts) {
    const f = DATA[key];
    if (!f) return '';
    const o = Object.assign({ accent: '#C6F432', ink: '#F2F4FA', still: false, label: '' }, opts || {});
    const n = f.frames.length;
    const kt = f.times.join(';');
    // de tussenstappen zijn al vloeiend verdeeld, dus lineair tussen de frames
    const anim = (attr, values) => (o.still || n < 2) ? '' :
      `<animate attributeName="${attr}" dur="${f.dur}s" repeatCount="indefinite" calcMode="linear" keyTimes="${kt}" values="${values}"/>`;
    // stilstaand: de meest kenmerkende houding (de tweede sleutelhouding, meestal het diepste punt)
    const keys = f.key || f.frames.map((_, i) => i);
    const base = o.still ? f.frames[keys[Math.min(1, keys.length - 1)]] : f.frames[0];
    let [bx, by, bw, bh] = f.box || [30, -32, 250, 172];
    if (o.tight) {
      // klein formaat (bv. 'Volgende' tijdens de rust): inzoomen op de beweging zelf
      let x0 = Infinity, x1 = -Infinity, y0 = Infinity;
      f.frames.forEach((fr) => {
        fr.lines.forEach((l) => l.split(' ').forEach((pt) => { const [x, y] = pt.split(',').map(Number); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); }));
        x0 = Math.min(x0, fr.head[0] - 9); x1 = Math.max(x1, fr.head[0] + 9); y0 = Math.min(y0, fr.head[1] - 9);
      });
      const pad = 10, y1 = 128, h = Math.max(y1 - y0 + pad, (x1 - x0 + 2 * pad) / (o.aspect || 1.6));
      const w = h * (o.aspect || 1.6);
      bx = (x0 + x1) / 2 - w / 2; by = y1 - h; bw = w; bh = h;
    }
    const cx = bx + bw / 2;
    let svg = `<svg viewBox="${bx} ${by} ${bw} ${bh}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="${o.label}">`;
    // zijaanzicht: grond + verre ledematen half doorzichtig; vooraanzicht: beide kanten even goed zichtbaar;
    // bovenaanzicht (liggend, van boven gezien): geen grondlijn
    if (f.view !== 'top') {
      svg += `<line x1="${bx + 8}" y1="122" x2="${bx + bw - 8}" y2="122" stroke="rgba(255,255,255,0.18)" stroke-width="2" stroke-linecap="round"/>`;
      svg += `<ellipse cx="${cx}" cy="123" rx="${bw * 0.32}" ry="3" fill="${o.accent}" opacity="0.16"/>`;
    } else if (!o.tight) {
      svg += `<rect x="${bx + 14}" y="${by + 10}" width="${bw - 28}" height="${bh - 20}" rx="14" fill="${o.accent}" opacity="0.06"/>`;
      svg += `<text x="${bx + 24}" y="${by + 26}" font-family="Barlow Condensed, sans-serif" font-size="11" font-weight="700" letter-spacing="1.5" fill="${o.ink}" opacity="0.5">VAN BOVEN GEZIEN</text>`;
    }
    (f.deco || []).forEach(([x1, y1, x2, y2]) => {
      svg += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="rgba(255,255,255,0.22)" stroke-width="3" stroke-linecap="round"/>`;
    });
    base.lines.forEach((pts, i) => {
      const values = f.frames.map((fr) => fr.lines[i]).join(';');
      const far = i < 2 && !f.view;
      svg += `<polyline points="${pts}" fill="none" stroke="${o.ink}" stroke-opacity="${far ? 0.42 : 1}" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round">${anim('points', values)}</polyline>`;
    });
    const hx = f.frames.map((fr) => fr.head[0]).join(';');
    const hy = f.frames.map((fr) => fr.head[1]).join(';');
    svg += `<circle cx="${base.head[0]}" cy="${base.head[1]}" r="8.5" fill="${o.ink}">${anim('cx', hx)}${anim('cy', hy)}</circle>`;
    return svg + '</svg>';
  }

  window.Figures = { render, keys: Object.keys(DATA) };
})();
