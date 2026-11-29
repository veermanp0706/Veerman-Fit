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
    const splines = Array(n - 1).fill('0.4 0 0.6 1').join(';');
    const anim = (attr, values) => (o.still || n < 2) ? '' :
      `<animate attributeName="${attr}" dur="${f.dur}s" repeatCount="indefinite" calcMode="spline" keyTimes="${kt}" keySplines="${splines}" values="${values}"/>`;
    // stilstaand: de meest kenmerkende houding (de tweede, meestal het diepste punt)
    const base = o.still ? f.frames[Math.min(1, n - 1)] : f.frames[0];
    const [bx, by, bw, bh] = f.box || [30, -32, 250, 172];
    const cx = bx + bw / 2;
    let svg = `<svg viewBox="${bx} ${by} ${bw} ${bh}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="${o.label}">`;
    svg += `<line x1="${bx + 8}" y1="122" x2="${bx + bw - 8}" y2="122" stroke="rgba(255,255,255,0.18)" stroke-width="2" stroke-linecap="round"/>`;
    svg += `<ellipse cx="${cx}" cy="123" rx="${bw * 0.32}" ry="3" fill="${o.accent}" opacity="0.16"/>`;
    (f.deco || []).forEach(([x1, y1, x2, y2]) => {
      svg += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="rgba(255,255,255,0.22)" stroke-width="3" stroke-linecap="round"/>`;
    });
    base.lines.forEach((pts, i) => {
      const values = f.frames.map((fr) => fr.lines[i]).join(';');
      const far = i < 2;
      svg += `<polyline points="${pts}" fill="none" stroke="${o.ink}" stroke-opacity="${far ? 0.42 : 1}" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round">${anim('points', values)}</polyline>`;
    });
    const hx = f.frames.map((fr) => fr.head[0]).join(';');
    const hy = f.frames.map((fr) => fr.head[1]).join(';');
    svg += `<circle cx="${base.head[0]}" cy="${base.head[1]}" r="8.5" fill="${o.ink}">${anim('cx', hx)}${anim('cy', hy)}</circle>`;
    return svg + '</svg>';
  }

  window.Figures = { render, keys: Object.keys(DATA) };
})();
