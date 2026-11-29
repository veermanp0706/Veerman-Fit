/* Geanimeerde stokfiguren per oefening (zijaanzicht). Elke houding heeft dezelfde lijnen met
   evenveel punten; SVG <animate> beweegt tussen de houdingen. Wordt vervangen door een video
   als static/media/<oefening>.mp4 bestaat. */
(function () {
  const PUSH_UP = { lines: ['90,120 90,98 90,76 165,96 205,107 245,118'], head: [75, 72] };

  const FIGURES = {
    pushups: {
      dur: 2.4, keyTimes: [0, 0.4, 0.5, 0.9, 1], dots: [[90, 120], [245, 118]],
      poses: [PUSH_UP,
        { lines: ['90,120 111,114 94,100 165,108 205,113 245,118'], head: [78, 98] }],
      frames: [0, 1, 1, 0, 0],
    },
    squats: {
      dur: 2.6, keyTimes: [0, 0.4, 0.5, 0.9, 1], dots: [[150, 120]],
      poses: [
        { lines: ['150,120 150,95 150,70 150,32', '150,34 150,52 150,70'], head: [150, 20] },
        { lines: ['150,120 165,100 141,107 165,78', '165,80 183,80 201,80'], head: [172, 68] }],
      frames: [0, 1, 1, 0, 0],
    },
    plank: {
      dur: 3.2, keyTimes: [0, 0.5, 1], dots: [[70, 120], [245, 118]],
      poses: [
        { lines: ['70,120 95,120 95,96 170,105 208,112 245,118'], head: [80, 90] },
        { lines: ['70,120 95,120 95,95 170,107 208,113 245,118'], head: [80, 89] }],
      frames: [0, 1, 0],
    },
    lunges: {
      dur: 2.6, keyTimes: [0, 0.4, 0.5, 0.9, 1], dots: [[104, 120], [176, 120]],
      poses: [
        { lines: ['104,120 122,97 140,74 160,97 176,120', '140,74 140,36', '140,38 130,56 138,72'], head: [140, 24] },
        { lines: ['104,120 122,118 140,98 170,97 176,120', '140,98 140,60', '140,62 130,80 138,96'], head: [140, 48] }],
      frames: [0, 1, 1, 0, 0],
    },
    burpees: {
      dur: 3.4, keyTimes: [0, 0.15, 0.35, 0.5, 0.65, 0.8, 1], viewBox: '40 -12 240 152',
      poses: [
        { lines: ['150,70 150,52 150,32 150,70 150,95 150,120'], head: [150, 20] },
        { lines: ['128,120 132,102 138,84 152,104 170,98 160,120'], head: [128, 76] },
        PUSH_UP,
        { lines: ['154,-6 152,8 150,24 150,60 150,85 150,110'], head: [150, 12] }],
      frames: [0, 1, 2, 1, 0, 3, 0],
    },
    climbers: {
      dur: 0.9, keyTimes: [0, 0.5, 1], dots: [[90, 120]],
      poses: [
        { lines: ['90,120 90,98 90,76 165,96 205,107 245,118', '165,96 135,106 150,118'], head: [75, 72] },
        { lines: ['90,120 90,98 90,76 165,96 135,106 150,118', '165,96 205,107 245,118'], head: [75, 72] }],
      frames: [0, 1, 0],
    },
  };

  function render(key, opts) {
    const f = FIGURES[key];
    if (!f) return '';
    const o = Object.assign({ accent: '#C6F432', ink: '#F2F4FA', still: false, label: '' }, opts || {});
    const n = f.frames.length;
    const kt = f.keyTimes.join(';');
    const splines = Array(n - 1).fill('0.4 0 0.6 1').join(';');
    const anim = (attr, values) => o.still ? '' :
      `<animate attributeName="${attr}" dur="${f.dur}s" repeatCount="indefinite" calcMode="spline" keyTimes="${kt}" keySplines="${splines}" values="${values}"/>`;
    const still = f.poses[o.stillPose != null ? o.stillPose : (f.frames.length > 2 ? 1 : 0)];
    const base = o.still ? still : f.poses[f.frames[0]];
    let svg = `<svg viewBox="${f.viewBox || '40 0 240 140'}" role="img" aria-label="${o.label}">`;
    svg += `<line x1="55" y1="122" x2="270" y2="122" stroke="rgba(255,255,255,0.18)" stroke-width="2" stroke-linecap="round"/>`;
    svg += `<ellipse cx="160" cy="123" rx="75" ry="3" fill="${o.accent}" opacity="0.18"/>`;
    base.lines.forEach((pts, i) => {
      const values = f.frames.map(fr => f.poses[fr].lines[i]).join(';');
      svg += `<polyline points="${pts}" fill="none" stroke="${o.ink}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round">${anim('points', values)}</polyline>`;
    });
    const hx = f.frames.map(fr => f.poses[fr].head[0]).join(';');
    const hy = f.frames.map(fr => f.poses[fr].head[1]).join(';');
    svg += `<circle cx="${base.head[0]}" cy="${base.head[1]}" r="9" fill="${o.ink}">${anim('cx', hx)}${anim('cy', hy)}</circle>`;
    (f.dots || []).forEach(([x, y]) => { svg += `<circle cx="${x}" cy="${y}" r="4" fill="${o.accent}"/>`; });
    return svg + '</svg>';
  }

  window.Figures = { render, keys: Object.keys(FIGURES) };
})();
