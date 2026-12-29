/* Fit – frontend. Vanilla JS, geen build-stap. Alle URL's zijn relatief (werkt via ingress én poort 8100). */
(() => {
  'use strict';

  // ---------- hulpjes ----------
  const $ = (s, el = document) => el.querySelector(s);
  const view = $('#view');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const DAYS = ['ZO', 'MA', 'DI', 'WO', 'DO', 'VR', 'ZA'];
  const MONTHS_FULL = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober', 'november', 'december'];
  const DAYS_FULL = ['Zondag', 'Maandag', 'Dinsdag', 'Woensdag', 'Donderdag', 'Vrijdag', 'Zaterdag'];
  const MONTHS = ['jan', 'feb', 'mrt', 'apr', 'mei', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec'];
  const ACCENT = '#C6F432', VIOLET = '#8E86FF';

  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const nl = (n, d = 1) => n == null ? '–' : Number(n).toLocaleString('nl-NL', { minimumFractionDigits: d, maximumFractionDigits: d });
  const signed = (n, d = 1) => n == null ? '' : (n > 0 ? '+' : n < 0 ? '−' : '±') + nl(Math.abs(n), d);
  const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
  /** Cijfers met vaste breedte, zodat een aftellende tijd niet verspringt. */
  const mono = (t) => String(t).split('').map((c) => `<span class="dg${/\d/.test(c) ? '' : ' sep'}">${c}</span>`).join('');
  /** Idem in SVG: elk teken op een vaste plek rond middelpunt cx (adv = breedte van een cijfer). */
  function svgMono(t, cx, adv) {
    const w = (c) => (/\d/.test(c) ? adv : adv * 0.5);
    const chars = String(t).split(''), total = chars.reduce((a, c) => a + w(c), 0);
    let x = cx - total / 2;
    return chars.map((c) => { const cxc = x + w(c) / 2; x += w(c); return `<tspan x="${cxc.toFixed(1)}">${c}</tspan>`; }).join('');
  }
  const parseDay = (d) => { const [y, m, dd] = d.split('-').map(Number); return new Date(y, m - 1, dd); };

  async function api(path, body) {
    const res = await fetch(path, body === undefined ? {} : {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.fout || `Fout ${res.status}`);
    return data;
  }

  let toastTimer;
  function toast(msg) {
    const t = $('#toast');
    t.textContent = msg; t.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { t.hidden = true; }, 3000);
  }

  const ICON = {
    gear: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>',
    close: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
    back: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>',
    minus: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" style="width:24px;height:24px;stroke-width:2.4"><path d="M5 12h14"/></svg>',
    plus: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" style="width:24px;height:24px;stroke-width:2.4"><path d="M12 5v14M5 12h14"/></svg>',
    moon: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" style="width:18px;height:18px"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>',
    jump: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" style="width:13px;height:13px;stroke-width:2.6"><path d="M12 4v10M8 8l4-4 4 4M5 20h14"/></svg>',
    chevL: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" style="width:18px;height:18px"><path d="M15 5l-7 7 7 7"/></svg>',
    chev: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" style="width:18px;height:18px"><path d="M9 5l7 7-7 7"/></svg>',
    fill: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h11l-3-3M20 17H9l3 3"/></svg>',
    list: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01"/></svg>',
    bulb: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" style="width:18px;height:18px;stroke:var(--violet)"><path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3z"/></svg>',
    check: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" style="width:16px;height:16px;stroke-width:3"><path d="M5 12l5 5 9-10"/></svg>',
    upload: '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" style="width:16px;height:16px"><path d="M12 16V4M7 9l5-5 5 5M4 20h16"/></svg>',
  };

  // ---------- grafieken ----------
  /** Lijnen met elk een eigen schaal, op een gedeelde tijd-as. */
  // Vloeiende lijn door de punten: monotone kubische spline (Fritsch-Carlson),
  // schiet niet door boven of onder de echte waarden.
  function smoothPath(P) {
    if (P.length === 1) return `M${P[0][0].toFixed(1)},${P[0][1].toFixed(1)}`;
    const n = P.length, d = [], m = [];
    for (let i = 0; i < n - 1; i++) {
      const dx = P[i + 1][0] - P[i][0];
      d.push(dx ? (P[i + 1][1] - P[i][1]) / dx : 0);
    }
    m[0] = d[0]; m[n - 1] = d[n - 2];
    for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
    for (let i = 0; i < n - 1; i++) {
      if (d[i] === 0) { m[i] = 0; m[i + 1] = 0; continue; }
      const a = m[i] / d[i], b = m[i + 1] / d[i], s = a * a + b * b;
      if (s > 9) { const t = 3 / Math.sqrt(s); m[i] = t * a * d[i]; m[i + 1] = t * b * d[i]; }
    }
    const f = (v) => v.toFixed(1);
    let out = `M${f(P[0][0])},${f(P[0][1])}`;
    for (let i = 0; i < n - 1; i++) {
      const h = (P[i + 1][0] - P[i][0]) / 3;
      out += `C${f(P[i][0] + h)},${f(P[i][1] + m[i] * h)} ${f(P[i + 1][0] - h)},${f(P[i + 1][1] - m[i + 1] * h)} ${f(P[i + 1][0])},${f(P[i + 1][1])}`;
    }
    return out;
  }

  // ---- grafiek met y-as links (en eventueel rechts) ----
  // ---- grafiek met y-as links (en eventueel rechts) ----
  function niceStep(raw) {
    const p = Math.pow(10, Math.floor(Math.log10(raw || 1)));
    for (const m of [1, 2, 2.5, 5, 10]) if (m * p >= raw) return m * p;
    return 10 * p;
  }
  function ticksFor(lo, hi, n, zero) {
    if (zero) lo = 0;
    if (hi - lo < 1e-9) { lo -= 1; hi += 1; }
    let step = niceStep((hi - lo) / (n - 1));
    for (let k = 0; k < 6; k++) {
      const start = Math.floor(lo / step) * step;
      if (start + step * (n - 1) >= hi - 1e-9) return Array.from({ length: n }, (_, i) => +(start + step * i).toFixed(6));
      step = niceStep(step * 1.01);
    }
    return Array.from({ length: n }, (_, i) => lo + (hi - lo) * i / (n - 1));
  }
  const fmtTick = (v) => Math.abs(v) >= 1000 ? Math.round(v).toLocaleString('nl-NL') : (Number.isInteger(v) ? String(v) : String(+v.toFixed(2)).replace('.', ','));
  /**
   * spec.left / spec.right: { unit, color, lines: [{pts, width, opacity}], bars: [[dag, waarde], ...], zero }
   * De rechter as gebruikt dezelfde rasterlijnen als de linker, met eigen waarden.
   */
  function axisChart(spec) {
    const W = 340, H = spec.h || 190, n = spec.ticks || 5;
    const pl = 36, pr = spec.right ? 40 : 10, pt = 22, pb = 22;
    const iw = W - pl - pr, ih = H - pt - pb;
    const sides = [spec.left, spec.right].filter(Boolean);
    const times = sides.flatMap((sd) => [...(sd.lines || []).flatMap((l) => l.pts), ...(sd.bars || [])].map((p) => parseDay(p[0]).getTime()));
    if (!times.length) return '';
    let x0 = Math.min(...times), x1 = Math.max(...times);
    const barSide = sides.find((sd) => sd.bars);
    const barW = barSide ? iw / Math.max(1, spec.slots || barSide.bars.length) : 0;
    if (spec.from) x0 = Math.min(x0, parseDay(spec.from).getTime());
    if (spec.to) x1 = Math.max(x1, parseDay(spec.to).getTime());
    if (x1 === x0) x1 = x0 + 864e5;
    const X = (t) => pl + barW / 2 + ((t - x0) / (x1 - x0)) * (iw - barW);
    const scale = (sd) => {
      const vs = [...(sd.lines || []).flatMap((l) => (l.scaleFrom || l.pts).map((p) => p[1])), ...(sd.bars || []).map((p) => p[1])];
      if (!vs.length) vs.push(0, 1);
      const tk = ticksFor(Math.min(...vs), Math.max(...vs), n, sd.zero);
      const lo = tk[0], hi = tk[tk.length - 1];
      return { tk, Y: (v) => pt + ih * (1 - (v - lo) / (hi - lo)) };
    };
    const L = scale(spec.left), R = spec.right ? scale(spec.right) : null;
    const txt = (x, y, t, anchor, fill, extra = '') => `<text x="${x}" y="${y}" text-anchor="${anchor}" font-family="Barlow, sans-serif" font-size="11" fill="${fill}" ${extra}>${t}</text>`;
    let svg = `<svg class="axis-chart" width="100%" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(spec.label || '')}">`;
    svg += `<text x="${pl - 6}" y="11" text-anchor="end" font-family="Barlow Condensed, sans-serif" font-size="12" font-weight="700" letter-spacing="1" fill="${spec.left.color}">${esc(spec.left.unit.toUpperCase())}</text>`;
    if (R) svg += `<text x="${W - pr + 6}" y="11" font-family="Barlow Condensed, sans-serif" font-size="12" font-weight="700" letter-spacing="1" fill="${spec.right.color}">${esc(spec.right.unit.toUpperCase())}</text>`;
    L.tk.forEach((v, i) => {
      const y = L.Y(v);
      svg += `<line x1="${pl}" y1="${y.toFixed(1)}" x2="${W - pr}" y2="${y.toFixed(1)}" stroke="rgba(255,255,255,${i === 0 ? 0.14 : 0.07})"/>`;
      svg += txt(pl - 6, (y + 4).toFixed(1), fmtTick(v), 'end', '#A3A9BC');
      if (R) svg += txt(W - pr + 6, (y + 4).toFixed(1), fmtTick(R.tk[i]), 'start', '#A3A9BC');
    });
    const drawSide = (sd, S) => {
      let out = '';
      if (sd.bars) {
        const bw = Math.max(2, barW * 0.62);
        sd.bars.forEach((b, i) => {
          const x = X(parseDay(b[0]).getTime()) - bw / 2, y = S.Y(b[1]);
          out += `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(1, pt + ih - y).toFixed(1)}" rx="${Math.min(3, bw / 3).toFixed(1)}" fill="${sd.color}" opacity="${i === sd.bars.length - 1 ? 1 : 0.4}"/>`;
          if (sd.labels) out += `<text x="${(x + bw / 2).toFixed(1)}" y="${(y - 4).toFixed(1)}" text-anchor="middle" font-family="Barlow Condensed, sans-serif" font-size="12" font-weight="700" fill="#A3A9BC">${fmtTick(b[1])}</text>`;
        });
      }
      for (const l of sd.lines || []) {
        if (!l.pts.length) continue;
        const P = l.pts.map((p) => [X(parseDay(p[0]).getTime()), S.Y(p[1])]);
        out += `<path d="${smoothPath(P)}" fill="none" stroke="${l.color || sd.color}" stroke-width="${l.width || 3}" stroke-opacity="${l.opacity || 1}" stroke-linecap="round" stroke-linejoin="round"${l.dash ? ` stroke-dasharray="${l.dash}"` : ''}/>`;
        if (l.dots) P.forEach(([x, y]) => { out += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${l.dots}" fill="${l.color || sd.color}"/>`; });
      }
      return out;
    };
    if (R) svg += drawSide(spec.right, R);
    svg += drawSide(spec.left, L);
    // x-as: begin, midden en eind
    const span = (x1 - x0) / 864e5;
    const fmtX = (t) => { const dd = new Date(t); return span <= 70 ? `${dd.getDate()} ${MONTHS[dd.getMonth()]}` : span > 1000 ? String(dd.getFullYear()) : `${MONTHS[dd.getMonth()]}${span > 400 ? " '" + String(dd.getFullYear()).slice(2) : ''}`; };
    const xs = [x0, (x0 + x1) / 2, x1];
    xs.forEach((t, i) => { svg += txt(X(t).toFixed(1), H - 5, fmtX(t), ['start', 'middle', 'end'][i], '#A3A9BC'); });
    return svg + '</svg>';
  }
  function lineChart(lines, { w = 310, h = 64, pad = 6 } = {}) {
    const all = lines.flatMap((l) => l.pts.map((p) => parseDay(p[0]).getTime()));
    if (!all.length) return '';
    const x0 = Math.min(...all), x1 = Math.max(...all) || x0 + 1;
    const X = (t) => x1 === x0 ? w / 2 : ((t - x0) / (x1 - x0)) * w;
    let svg = `<svg width="100%" height="${h}" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true">`;
    svg += `<line x1="0" y1="${h / 2}" x2="${w}" y2="${h / 2}" stroke="rgba(255,255,255,0.07)"/>`;
    for (const l of lines) {
      if (!l.pts.length) continue;
      const vs = (l.scaleFrom || l.pts).map((p) => p[1]);
      const lo = Math.min(...vs), hi = Math.max(...vs), span = hi - lo || 1;
      const Y = (v) => pad + (1 - (v - lo) / span) * (h - 2 * pad);
      const P = l.pts.map((p) => [X(parseDay(p[0]).getTime()), Y(p[1])]);
      svg += `<path d="${smoothPath(P)}" fill="none" stroke="${l.color}" stroke-width="${l.width || 3}" stroke-opacity="${l.opacity || 1}" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>`;
    }
    return svg + '</svg>';
  }

  function ring(count, total, size = 86) {
    const c = 2 * Math.PI * 44, dash = (Math.min(count, total) / total) * c;
    return `<svg width="${size}" height="${size}" viewBox="0 0 104 104" role="img" aria-label="Weekdoel: ${count} van ${total} dagen">
      <circle cx="52" cy="52" r="44" fill="none" stroke="rgba(255,255,255,0.1)" stroke-width="10"/>
      <circle cx="52" cy="52" r="44" fill="none" stroke="${ACCENT}" stroke-width="10" stroke-linecap="round" stroke-dasharray="${dash.toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 52 52)"/>
      <text x="52" y="54" text-anchor="middle" font-family="Barlow Condensed, sans-serif" font-size="30" font-weight="800" fill="#F2F4FA">${count}/${total}</text>
      <text x="52" y="70" text-anchor="middle" font-family="Barlow Condensed, sans-serif" font-size="10" font-weight="700" letter-spacing="1" fill="#A3A9BC">DEZE WEEK</text></svg>`;
  }

  const setsText = (ex) => (ex.kind === 'time'
    ? (ex.sets > 1 ? `${ex.sets} × ${ex.target} s` : `${ex.target} s`)
    : `${ex.sets} × ${ex.target}`) + (ex.per_side ? ' p.k.' : '');
  const ICON_SWAP = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" style="width:18px;height:18px"><path d="M7 4L3 8l4 4M3 8h13a4 4 0 0 1 4 4M17 20l4-4-4-4M21 16H8a4 4 0 0 1-4-4"/></svg>';

  function greeting() {
    const h = new Date().getHours();
    return h < 12 ? 'Goedemorgen' : h < 18 ? 'Goedemiddag' : 'Goedenavond';
  }

  // ---------- router ----------
  const ROUTES = { vandaag: renderToday, training: renderTraining, instellingen: renderSettings };
  const TAB_OF = {};
  let flow = null; // actieve training

  function route() {
    if (flow) return;
    const name = (location.hash || '#vandaag').slice(1);
    const fn = ROUTES[name] || renderToday;
    document.querySelectorAll('#tabs a').forEach((a) => a.classList.toggle('on', a.dataset.tab === (TAB_OF[name] || name)));
    view.classList.remove('flow');
    fn().catch((e) => { view.innerHTML = `<div class="card empty"><div class="h1">Oeps</div><p class="muted">${esc(e.message)}</p></div>`; });
    window.scrollTo(0, 0);
  }
  window.addEventListener('hashchange', route);

  // ---------- vandaag ----------
  const WEIGHT_PERIODS = [['3m', '3 mnd', 'in 3 maanden'], ['1j', 'Jaar', 'in een jaar'], ['5j', '5 jaar', 'in 5 jaar']];
  let weightPeriod = (() => { try { return localStorage.getItem('fit.weightPeriod') || '3m'; } catch (e) { return '3m'; } })();
  async function renderToday() {
    const d = await api('api/vandaag?gewicht=' + weightPeriod);
    const date = parseDay(d.date);
    const p = d.plan;
    const ci = cycleIndex(d.cycle, p.day);
    // training: de ring loopt vol naar de volgende mijlpaal van je reeks
    const goal = [7, 14, 30, 60, 100].find((m) => m > d.streak) || (Math.floor(d.streak / 100) + 1) * 100;
    const goalName = { 7: 'een week', 14: 'twee weken' }[goal] || `${goal} dagen`;
    const left = goal - d.streak;
    const record = d.streak > 0 && d.streak >= d.longest ? 'je record' : `record ${d.longest} ${d.longest === 1 ? 'dag' : 'dagen'}`;
    const streakLine = d.streak === 0 ? 'Train vandaag om een nieuwe reeks te beginnen'
      : `Nog <span class="accent" style="font-weight:600">${left} ${left === 1 ? 'dag' : 'dagen'}</span> tot ${goalName} op rij · ${record}`;
    const next = ci >= 0 ? [1, 2].map((k) => d.cycle[(ci + k) % d.cycle.length].name).filter((n, i, a) => n !== p.day_name && a.indexOf(n) === i) : [];
    const training = `
      <section class="card">
        ${cardHead('Training', 'Bekijk', '#training')}
        <div class="row" style="gap:16px;margin-top:10px">
          ${bigRing(d.streak / goal, ACCENT, `<div class="num" style="font-size:30px;line-height:1">${d.streak}</div><div class="small muted" style="font-size:11px">op rij</div>`)}
          <div class="grow">
            <div class="small muted" style="font-size:12px;font-weight:600;letter-spacing:.06em;text-transform:uppercase">Vandaag</div>
            <div class="num" style="font-size:26px;line-height:1.05;text-transform:uppercase;margin-top:2px">${esc(p.day_name)}</div>
            <div class="small muted" style="font-size:14px;margin-top:4px">${p.minutes} min · niveau ${p.level}</div>
            ${next.length ? `<div class="small muted" style="margin-top:4px">Daarna: ${esc(next[0])}${next[1] ? ', dan ' + esc(next[1]) : ''}</div>` : ''}
          </div>
        </div>
        <div class="small muted" style="margin-top:12px">${streakLine}</div>
        ${d.trained_today ? '' : `<label class="quiet compact${d.quiet ? ' on' : ''}"><span class="violet">${ICON.moon}</span>
          <span class="grow small"><strong style="font-weight:600;color:var(--ink)">Stil</strong>${d.quiet_before ? ` · automatisch vóór ${esc(d.quiet_before)}` : ' · geen springoefeningen'}</span>
          <span class="switch"><input type="checkbox" id="quiet"${d.quiet ? ' checked' : ''} aria-label="Stille training"><span></span></span></label>`}
        <button class="btn ${d.trained_today ? 'ghost' : ''}" id="start" style="margin-top:12px">${d.trained_today ? 'Gedaan ✓ · nog een training' : 'Start training'}</button>
      </section>`;
    // gewicht: één punt per meetdag, periode naar keuze
    const w = d.body.weight, f = d.body.bodyfat, goalW = d.body.goal;
    let goalLine = '';
    if (goalW) {
      if (goalW.reached) goalLine = `<span class="accent" style="font-weight:600">Doel ${nl(goalW.goal)} kg gehaald!</span>`;
      else { const e = goalW.eta ? parseDay(goalW.eta) : null;
        goalLine = `Doel <b style="font-weight:600;color:var(--ink)">${nl(goalW.goal)} kg</b> · nog ${nl(goalW.left)} kg · ${e ? `verwacht rond <span class="accent" style="font-weight:600">${e.getDate()} ${MONTHS_FULL[e.getMonth()]}${e.getFullYear() !== new Date().getFullYear() ? ' ' + e.getFullYear() : ''}</span>` : 'nog niet te voorspellen'}`; }
    }
    const per = WEIGHT_PERIODS.find((x) => x[0] === d.body.period) || WEIGHT_PERIODS[0];
    let measured = '';
    if (w) { const ts = new Date(w.ts); const dayIso = isoDay(ts);
      measured = `Gemeten ${dayIso === isoDay(new Date()) ? 'vandaag' : shortDate(dayIso)} ${String(ts.getHours()).padStart(2, '0')}:${String(ts.getMinutes()).padStart(2, '0')}`; }
    const prevLine = w && w.delta_prev != null ? `${signed(w.delta_prev)} kg${f && f.delta_prev != null ? ` en ${signed(f.delta_prev)} %-punt` : ''} sinds vorige meting (${shortDate(w.prev_day)})` : '';
    const seg = `<div class="seg wide" role="group" aria-label="Periode" style="margin-top:14px">${WEIGHT_PERIODS.map(([k, label]) =>
      `<button type="button" data-wp="${k}" aria-pressed="${k === per[0]}" class="${k === per[0] ? 'on' : ''}">${label}</button>`).join('')}</div>`;
    // doellijn over de hele breedte van de grafiek, ook als de vetlijn verder doorloopt
    const allDays = w ? [...w.line, ...(f ? f.line : [])].map((p) => p[0]).sort() : [];
    const chart = w && w.line.length > 1 ? `<div style="margin-top:10px">${axisChart({ h: 150, ticks: 3,
        label: `Gewicht${f ? ' (kg, linker as) en vetpercentage (%, rechter as)' : ' in kg'} ${per[2]}, één punt per meting`,
        left: { unit: 'kg', color: ACCENT, lines: [{ pts: w.line, width: 1.5, dots: w.line.length <= 60 ? 3 : 0 },
          ...(goalW && !goalW.reached ? [{ pts: [[allDays[0], goalW.goal], [allDays[allDays.length - 1], goalW.goal]], width: 1.2, dash: '4 4', opacity: 0.7 }] : [])] },
        ...(f && f.line.length > 1 ? { right: { unit: '%', color: VIOLET, lines: [{ pts: f.line, width: 1.5, dots: f.line.length <= 60 ? 3 : 0 }] } } : {}) })}</div>`
      : `<p class="small muted" style="margin:12px 0 0">Nog te weinig metingen ${per[2]} voor een grafiek.</p>`;
    const gewicht = !w ? `
      <section class="card soft">${cardHead('Gewicht')}
        <p class="small muted" style="margin:8px 0 0">Nog geen metingen. Koppel de sensoren in Instellingen.</p></section>` : `
      <section class="card">
        <div class="between" style="min-height:28px"><h2 class="eyebrow" style="margin:0">Gewicht</h2><span class="small muted" style="font-size:12px">${measured}</span></div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:8px">
          <div><div class="num accent" style="font-size:34px;line-height:1.1">${nl(w.value)} <span class="muted" style="font-size:15px">KG</span></div><div class="small" style="color:var(--ink)">${w.delta != null ? `${signed(w.delta)} kg ${per[2]}` : ''}</div></div>
          <div><div class="num violet" style="font-size:34px;line-height:1.1">${f ? nl(f.value) : '–'} <span class="muted" style="font-size:15px">%</span></div><div class="small" style="color:var(--ink)">${f ? 'vet' + (f.delta != null ? ` · ${signed(f.delta)} %-punt` : '') : ''}</div></div>
        </div>
        ${prevLine ? `<div class="small muted" style="margin-top:6px;font-size:12px">${prevLine}</div>` : ''}
        ${goalLine ? `<div class="small muted goal-line" style="margin-top:8px">${goalLine}</div>` : ''}
        ${seg}${chart}
      </section>`;
    const rk = d.rank;
    const rankBtn = `<button class="rank-btn" id="rank" aria-label="Rang: ${esc(rk.name)}. Bekijk alle rangen">${insignia(rk.index, 22)}<span>${esc(rk.name)}</span></button>`;
    const ts = d.test;
    const testCard = ts.due ? `
      <section class="card test-card">
        ${cardHead('Testdag')}
        <div class="num" style="font-size:30px;line-height:1.05;text-transform:uppercase;margin-top:6px">Hoe sterk ben je nu?</div>
        <p class="small muted" style="margin:6px 0 0">Elke 4 weken drie korte tests in plaats van je training. Ongeveer 8 minuten. Telt dubbel voor je rang.</p>
        <div class="list" style="margin-top:8px">${ts.tests.map((t, i) => `<div class="item"><span class="num muted" style="width:20px">${i + 1}</span><span class="grow"><span style="display:block">${esc(t.name)}</span><span class="small muted">${esc(t.desc)}</span></span>
          <span class="small muted">${t.last == null ? '' : 'vorige ' + (t.kind === 'time' ? mmss(t.last) : t.last)}</span></div>`).join('')}</div>
        <button class="btn" id="test-go" style="margin-top:12px">Start testdag</button>
        <button class="btn ghost" id="test-later" style="margin-top:8px">Liever morgen</button>
      </section>` : '';
    const c = d.challenge;
    const chCard = `<section class="card">${cardHead(`Uitdaging ${c.month}`)}
      <div class="row" style="gap:14px;margin-top:8px">${bigRing(c.done / c.target, c.reached ? ACCENT : c.on_track ? ACCENT : VIOLET, `<div class="num" style="font-size:18px">${Math.min(100, Math.round(c.done / c.target * 100))}%</div>`, 64)}
        <div class="grow"><div class="num" style="font-size:22px;text-transform:uppercase;line-height:1.05">${nl(c.target, 0)} ${esc(c.label)}</div>
        <div class="small muted" style="margin-top:4px">${nl(c.done, 0)} gedaan · ${c.reached ? '<span class="accent" style="font-weight:600">gehaald!</span>' : `nog ${nl(c.left, 0)} in ${c.days_left} ${c.days_left === 1 ? 'dag' : 'dagen'} · <span class="${c.on_track ? 'accent' : 'violet'}" style="font-weight:600">${c.on_track ? 'op schema' : 'achter op schema'}</span>`}</div></div></div></section>`;
    const yc = d.year_card;
    const yearCard = yc ? `<button class="card year-card" id="year" aria-label="Bekijk jouw ${yc.year}"><div class="eyebrow" style="color:var(--ink)">Jouw ${yc.year}</div>
      <div class="num" style="font-size:28px;text-transform:uppercase;line-height:1.05;margin-top:4px">${yc.trainings} trainingen</div>
      <div class="small" style="color:#E3E6EF;margin-top:4px">Bekijk je jaaroverzicht ${ICON.chev}</div></button>` : '';
    view.innerHTML = `${tabHeader(`${DAYS[date.getDay()]} ${date.getDate()} ${MONTHS[date.getMonth()].toUpperCase()}`, 'Vandaag', rankBtn)}${yearCard}${testCard || training}${chCard}${gewicht}`;
    $('#rank').onclick = () => rankSheet(rk);
    if (yc) $('#year').onclick = () => yearReview(yc.year);
    if (ts.due) {
      $('#test-go').onclick = () => startTest(ts);
      $('#test-later').onclick = async () => { try { await api('api/test/later', {}); } catch (e) { toast(e.message); } renderToday(); };
    } else $('#start').onclick = startWorkout;
    view.querySelectorAll('[data-wp]').forEach((b) => { b.onclick = () => {
      weightPeriod = b.dataset.wp;
      try { localStorage.setItem('fit.weightPeriod', weightPeriod); } catch (e) { /* geen opslag: alleen deze sessie */ }
      renderToday();
    }; });
    const q = $('#quiet');
    if (q) q.onchange = async () => {
      q.disabled = true;
      try { await api('api/training/stil', { on: q.checked }); toast(q.checked ? 'Stil: springoefeningen vervangen' : 'Stille training uit'); }
      catch (e) { toast(e.message); }
      renderToday();
    };
  }
  const cycleIndex = (cycle, day) => (cycle || []).findIndex((c) => c.type === day);

  // ---------- oefening wisselen ----------
  async function swapSheet(index, done) {
    let anyGroup = false, onlyQuiet = null, picked = null, data;
    const sheet = openSheet(`<div id="sw-body"><p class="muted">Laden…</p></div>`);
    async function load() {
      data = await api(`api/training/alternatieven?index=${index}${anyGroup ? '&alle=1' : ''}`);
      if (onlyQuiet === null) onlyQuiet = data.quiet;
      draw();
    }
    function draw() {
      const opts = data.options.filter((o) => !(onlyQuiet && o.jump));
      if (!opts.find((o) => o.key === picked)) picked = opts.length ? opts[0].key : null;
      const tag = (o) => o.jump ? `<span class="tag jump">${ICON.jump} SPRINGT</span>` : `<span class="tag stil">${ICON.moon.replace('18px;height:18px', '13px;height:13px')} STIL</span>`;
      const unit = (o) => o.kind === 'time' ? `${o.target} s` : `${o.target}×${o.per_side ? ' per kant' : ''}`;
      $('#sw-body', sheet).innerHTML = `
        <div class="between" style="align-items:flex-start">
          <div><div class="eyebrow">Wissel · oefening ${index + 1}</div><h2 id="sheet-title" class="h1" style="font-size:30px">${esc(data.current.name)}</h2></div>
          <button class="icon-btn" data-close aria-label="Sluiten">${ICON.close}</button></div>
        <p class="small muted" style="margin:8px 0 0">Kies een oefening${anyGroup ? '' : ' uit dezelfde groep'}. Het doel past zich aan je niveau aan.</p>
        <div class="row" style="gap:8px;margin-top:12px;flex-wrap:wrap">
          <button class="chip${onlyQuiet ? ' on violet-chip' : ''}" id="sw-quiet" aria-pressed="${onlyQuiet}">${ICON.moon.replace('18px;height:18px', '14px;height:14px')} Alleen stil</button>
          <button class="chip${anyGroup ? ' on' : ''}" id="sw-any" aria-pressed="${anyGroup}">Andere groep</button></div>
        <div style="display:flex;flex-direction:column;gap:2px;margin-top:10px">${opts.map((o) => `
          <button class="pick${o.key === picked ? ' on' : ''}" data-key="${o.key}" aria-pressed="${o.key === picked}"><span style="min-width:0"><span class="ellipsis" style="display:block;font-size:16px">${esc(o.name)}</span>
            <span class="small muted">${esc(GROUP_NAMES[o.group] || '')} · ${unit(o)}${o.on_level ? '' : ' · buiten je niveau'}</span></span>${tag(o)}</button>`).join('') || '<p class="small muted">Geen andere oefening gevonden.</p>'}</div>
        <button class="btn" id="sw-ok" style="margin-top:12px"${picked ? '' : ' disabled'}>${picked ? 'Wissel naar ' + esc(data.options.find((o) => o.key === picked).name) : 'Kies een oefening'}</button>`;
      sheet.querySelectorAll('[data-close]').forEach((x) => { x.onclick = closeSheet; });
      $('#sw-quiet', sheet).onclick = () => { onlyQuiet = !onlyQuiet; draw(); };
      $('#sw-any', sheet).onclick = () => { anyGroup = !anyGroup; load(); };
      sheet.querySelectorAll('[data-key]').forEach((b) => { b.onclick = () => { picked = b.dataset.key; draw(); }; });
      const ok = $('#sw-ok', sheet);
      guard(ok, async () => {
        try { const plan = await api('api/training/wissel', { index, key: picked }); closeSheet(); done(plan); }
        catch (e) { toast(e.message); }
      });
    }
    load().catch((e) => { toast(e.message); closeSheet(); });
  }
  const GROUP_NAMES = { push: 'Duwen', legs: 'Benen', core: 'Core', back: 'Rug', cardio: 'Conditie', stability: 'Stabiliteit' };

  // ---------- rangen ----------
  /** Rangteken: 0 rekruut (rondje), 1-3 strepen, 4 strepen + boog, 5+ sterren. */
  function insignia(n, size = 30, color = ACCENT) {
    let s = `<svg width="${size}" height="${size}" viewBox="0 0 40 40" aria-hidden="true">`;
    if (n === 0) s += `<circle cx="20" cy="20" r="6" fill="none" stroke="${color}" stroke-width="3"/>`;
    else if (n <= 4) {
      const k = Math.min(n, 3), top = 20 - (k - 1) * 4.5 - (n === 4 ? 3 : 0);
      for (let i = 0; i < k; i++) { const y = top + i * 9; s += `<path d="M8 ${y} L20 ${y + 8} L32 ${y}" fill="none" stroke="${color}" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>`; }
      if (n === 4) s += `<path d="M9 ${top + 27} Q20 ${top + 34} 31 ${top + 27}" fill="none" stroke="${color}" stroke-width="3.6" stroke-linecap="round"/>`;
    } else {
      const k = Math.min(n - 4, 4);
      const pos = { 1: [[20, 20]], 2: [[13, 20], [27, 20]], 3: [[10, 24], [20, 14], [30, 24]], 4: [[12, 13], [28, 13], [12, 28], [28, 28]] }[k];
      pos.forEach(([cx, cy]) => {
        const pts = Array.from({ length: 10 }, (_, j) => { const r = j % 2 ? 3.6 : 8.5; return `${(cx + r * Math.sin(Math.PI * j / 5)).toFixed(1)},${(cy - r * Math.cos(Math.PI * j / 5)).toFixed(1)}`; }).join(' ');
        s += `<polygon points="${pts}" fill="${color}"/>`;
      });
    }
    return s + '</svg>';
  }
  function rankSheet(r) {
    const rows = r.all.map((x, i) => {
      const done = r.points >= x.need, cur = i === r.index, nxt = i === r.index + 1;
      const bar = nxt ? `<div class="rbar"><div style="width:${Math.min(100, (r.points - r.all[r.index].need) / (x.need - r.all[r.index].need) * 100).toFixed(0)}%"></div></div>
        <div class="small muted" style="font-size:12px;margin-top:4px">Nog ${x.need - r.points} ${x.need - r.points === 1 ? 'training' : 'trainingen'} · ${r.points} van ${x.need}</div>` : '';
      return `<div class="rank-row" style="opacity:${done || nxt ? 1 : 0.55}">${insignia(i, 34, done ? ACCENT : '#A3A9BC')}
        <div class="grow"><div class="num" style="font-size:19px;text-transform:uppercase">${x.name}</div>${bar}</div>
        ${cur ? '<span class="pill">NU</span>' : `<span class="small muted">${x.need} trainingen</span>`}</div>`;
    }).join('');
    const sheet = openSheet(`<div class="between" style="align-items:flex-start"><div><div class="eyebrow">Jouw rang</div>
        <div class="row" style="gap:10px;margin-top:4px">${insignia(r.index, 48)}<h2 id="sheet-title" class="h1" style="font-size:34px;margin:0">${r.name}</h2></div></div>
        <button class="icon-btn" data-close aria-label="Sluiten">${ICON.close}</button></div>
      <p class="small muted" style="margin:6px 0 8px">Elke voltooide training telt. Een testdag telt dubbel.</p>${rows}`);
    sheet.querySelectorAll('[data-close]').forEach((x) => { x.onclick = closeSheet; });
  }

  // ---------- jaaroverzicht ----------
  async function yearReview(year) {
    let d;
    try { d = await api('api/jaaroverzicht?jaar=' + year); } catch (e) { toast(e.message); return; }
    const big = (v, l, c = 'var(--ink)') => `<div><div class="num" style="font-size:76px;line-height:.95;color:${c}">${v}</div><div style="font-size:17px;color:#E3E6EF">${l}</div></div>`;
    const hours = `${Math.floor(d.seconds / 3600)}:${String(Math.round(d.seconds % 3600 / 60)).padStart(2, '0')}`;
    const fd = parseDay(d.first_day);
    const since = fd.getMonth() === 0 && fd.getDate() <= 7 ? `in ${d.year}` : `sinds ${fd.getDate()} ${MONTHS_FULL[fd.getMonth()]}`;
    const slides = [
      { bg: 'linear-gradient(160deg,#1B2A05 0%,#07080F 60%)', html: big(nl(d.trainings, 0), `trainingen ${since}`, ACCENT) + big(nl(d.reps, 0), 'herhalingen') + big(hours, 'uur getraind') + `<div style="font-size:15px;color:#E3E6EF">Gemiddeld ${nl(d.per_week)} trainingen per week.</div>` },
      { bg: 'linear-gradient(160deg,#16123F 0%,#07080F 60%)', html: big(d.longest, 'dagen: je langste reeks', ACCENT) + (d.favorite ? `<div><div class="num" style="font-size:44px;line-height:1;text-transform:uppercase">${esc(d.favorite.name)}</div><div style="font-size:17px;color:#E3E6EF">je favoriet: ${nl(d.favorite.reps, 0)} keer gedaan</div></div>` : '') + big(d.records, d.records === 1 ? 'record gebroken' : 'records gebroken', VIOLET) },
      { bg: 'linear-gradient(160deg,#24300A 0%,#0E0B26 70%)', html: (d.weight_delta != null ? big(signed(d.weight_delta), 'kilo dit jaar', ACCENT) : '') + `<div class="row" style="gap:12px">${insignia(d.rank.index, 64)}<div><div style="font-size:15px;color:#E3E6EF">Je eindigt ${d.year} als</div><div class="num" style="font-size:40px;text-transform:uppercase;line-height:1">${d.rank.name}</div></div></div>` + `<div style="font-size:17px;color:#E3E6EF">Op naar ${d.year + 1}.${d.rank.next ? ` Volgende rang: ${d.rank.next.name}, nog ${d.rank.next.left} ${d.rank.next.left === 1 ? 'training' : 'trainingen'}.` : ''}</div>` },
    ];
    let i = 0;
    const el = document.createElement('div');
    el.className = 'story';
    el.setAttribute('role', 'dialog');
    el.setAttribute('aria-label', `Jouw ${d.year}`);
    document.body.appendChild(el);
    const draw = () => {
      el.style.background = slides[i].bg;
      el.innerHTML = `<div class="story-bars">${slides.map((_, j) => `<span class="${j <= i ? 'on' : ''}"></span>`).join('')}</div>
        <div class="between"><span class="eyebrow" style="color:var(--ink)">Jouw ${d.year}</span><button class="icon-btn" id="st-close" aria-label="Sluiten">${ICON.close}</button></div>
        <div class="story-body">${slides[i].html}</div>
        <button class="btn${i === slides.length - 1 ? '' : ' glass'}" id="st-next">${i === slides.length - 1 ? 'Klaar' : 'Verder'}</button>`;
      $('#st-close', el).onclick = (e) => { e.stopPropagation(); el.remove(); };
      $('#st-next', el).onclick = (e) => { e.stopPropagation(); if (i < slides.length - 1) { i++; draw(); } else el.remove(); };
    };
    draw();
  }

  // ---------- testdag ----------
  async function startTest(test) {
    try { audio = audio || new (window.AudioContext || window.webkitAudioContext)(); audio.resume && audio.resume(); } catch { audio = null; }
    flow = { test: true, step: 0, values: {}, started: Date.now(), tick: null, raf: null, wake: null, info: test };
    try { flow.wake = await navigator.wakeLock?.request('screen'); } catch { /* niet ondersteund */ }
    document.body.classList.add('in-flow');
    view.classList.add('flow');
    renderTestStep();
  }
  function testTop(i, title, text) {
    const seg = [0, 1, 2].map((k) => `<div class="${k <= i ? 'on' : ''}"></div>`).join('');
    return `<header class="row" style="align-items:flex-start"><button class="icon-btn" id="tx" aria-label="Test stoppen">${ICON.close}</button>
      <div class="grow" style="margin-left:12px"><div class="eyebrow" style="font-size:13px">Testdag · test ${i + 1} van 3</div>
      <div class="segments" style="grid-template-columns:repeat(3,minmax(0,1fr))">${seg}</div></div></header>
      <div><h1 class="h1" style="font-size:46px;line-height:.95;margin:6px 0 0">${title}</h1><p class="muted" style="font-size:15px;line-height:1.45;margin:8px 0 0">${text}</p></div>`;
  }
  function renderTestStep() {
    stopTimers();
    const t = flow.info.tests[flow.step], last = t.last;
    const fig = `<div class="figure short">${Figures.render(t.key, { still: reduced, label: 'Animatie: ' + t.name })}</div>`;
    if (t.key === 'plank') {
      // stopwatch: tel op tot je stopt
      let start = null, val = flow.values.plank || 0;
      view.innerHTML = `${testTop(flow.step, 'Plank', 'Op je onderarmen, lichaam in één rechte lijn. Hou vol zo lang het netjes gaat en tik dan op Stop.')}${fig}
        <section class="card" style="text-align:center;padding:14px"><div class="eyebrow" style="font-size:13px">Tijd${last ? ' · vorige test ' + mmss(last) : ''}</div>
          <div class="num" id="pv" style="font-size:84px;line-height:1;margin-top:4px">${mono(mmss(val))}</div>
          <div class="small muted" id="pn" style="margin-top:6px">${last ? `Haal ${mmss(last + 1)} voor een nieuw testrecord` : 'Je eerste test: dit wordt je startpunt'}</div></section>
        <div class="flow-bottom"><button class="btn big" id="pgo">Start</button></div>`;
      $('#pgo').onclick = () => {
        if (!start) {
          start = Date.now(); beep(880, 120);
          $('#pgo').textContent = 'Stop';
          flow.tick = setInterval(() => { val = Math.floor((Date.now() - start) / 1000); $('#pv').innerHTML = mono(mmss(val)); if (last && val === last + 1) beep(1318, 200); }, 200);
        } else { flow.values.plank = Math.floor((Date.now() - start) / 1000); nextTest(); }
      };
    } else {
      const isSq = t.key === 'squats';
      let n = flow.values[t.key] || 0, phase = isSq ? 'ready' : 'count';
      const draw = () => {
        view.innerHTML = `${testTop(flow.step, isSq ? 'Squats in 1 minuut' : 'Max push-ups', isSq ? 'Tik op Start. Doe in 60 seconden zoveel mogelijk squats en vul daarna je aantal in.' : 'Zoveel mogelijk in één keer, met goede vorm. Stop zodra het niet meer netjes gaat; even pauzeren in de plankhouding mag.')}${fig}
          ${phase === 'timer' ? `<section class="card" style="text-align:center;padding:14px"><div class="eyebrow" style="font-size:13px">Nog</div><div class="num" id="sqv" style="font-size:84px;line-height:1">${mono('1:00')}</div></section>
            <div class="flow-bottom"><button class="btn big ghost" id="sqstop">Eerder stoppen</button></div>`
          : phase === 'ready' ? `<div class="flow-bottom"><button class="btn big" id="sqgo">Start 1 minuut</button></div>`
          : `<section class="card" style="text-align:center;padding:14px"><div class="eyebrow" style="font-size:13px">Aantal${last ? ' · vorige test ' + last : ''}</div>
              <div class="counter"><button id="tm" aria-label="Eén minder">${ICON.minus}</button><div class="num" id="tv">${n}</div><button id="tp" aria-label="Eén meer">${ICON.plus}</button></div>
              <div class="small muted" id="tn" style="margin-top:6px"></div></section>
            <div class="flow-bottom"><button class="btn big" id="tok">${flow.step === 2 ? 'Klaar · uitslag' : 'Klaar · volgende test'}</button></div>`}`;
        $('#tx').onclick = () => { if (confirmLeave()) endFlow(); };
        if (phase === 'count') {
          const note = () => { $('#tn').textContent = last ? (n > last ? 'Nieuw testrecord!' : `Nog ${last + 1 - n} voor een nieuw testrecord`) : 'Je eerste test: dit wordt je startpunt'; };
          note();
          $('#tm').onclick = () => { n = Math.max(0, n - 1); $('#tv').textContent = n; note(); };
          $('#tp').onclick = () => { n += 1; $('#tv').textContent = n; note(); };
          guard($('#tok'), () => { flow.values[t.key] = n; nextTest(); });
        } else if (phase === 'ready') {
          $('#sqgo').onclick = () => {
            phase = 'timer'; draw(); beep(880, 120);
            const end = Date.now() + 60000;
            flow.tick = setInterval(() => {
              const left = Math.max(0, Math.ceil((end - Date.now()) / 1000));
              const el = $('#sqv'); if (el) el.innerHTML = mono(mmss(left));
              if (left <= 5 && left > 0 && left !== flow.lastBeep) { flow.lastBeep = left; beep(880, 120); }
              if (left === 0) { stopTimers(); beep(1318, 600); phase = 'count'; draw(); }
            }, 200);
            $('#sqstop').onclick = () => { stopTimers(); phase = 'count'; draw(); };
          };
        }
      };
      draw();
      return;
    }
    $('#tx').onclick = () => { if (confirmLeave()) endFlow(); };
  }
  const confirmLeave = () => confirm('Testdag stoppen? Er wordt niets opgeslagen.');
  function nextTest() {
    stopTimers();
    if (flow.step < 2) { flow.step += 1; renderTestStep(); return; }
    finishTest();
  }
  async function finishTest() {
    let r;
    try { r = await api('api/test', Object.assign({ duration_s: Math.round((Date.now() - flow.started) / 1000) }, flow.values)); }
    catch (e) { toast(e.message); return endFlow(); }
    const fmt = (k, v) => v == null ? '–' : k === 'plank' ? mmss(v) : String(v);
    const better = flow.info.tests.filter((t) => r.previous[t.key] != null && r.values[t.key] > r.previous[t.key]).length;
    const rows = flow.info.tests.map((t) => {
      const v = r.values[t.key], p = r.previous[t.key];
      const diff = p == null ? '' : t.key === 'plank' ? (v - p >= 0 ? '+' : '−') + mmss(Math.abs(v - p)) : signed(v - p, 0);
      const hist = r.history.map((h) => [h.day, h.values[t.key] || 0]).filter((h) => h[1] > 0);
      return `<div class="item" style="align-items:center"><span class="grow"><span style="display:block;font-weight:600">${esc(t.name)}</span>
        <span class="num" style="font-size:30px">${fmt(t.key, v)}</span> <span class="small ${p != null && v > p ? 'accent' : 'muted'}" style="font-weight:600">${diff}</span></span>
        ${hist.length > 1 ? `<span style="width:96px">${lineChart([{ pts: hist, color: ACCENT, width: 2 }], { h: 34 })}</span>` : ''}</div>`;
    }).join('');
    const nd = parseDay(r.next);
    view.innerHTML = `<div style="margin-top:16px"><div class="eyebrow accent" style="font-size:15px;letter-spacing:.2em">Testdag klaar</div>
        <h1 class="h1" style="font-size:42px;line-height:.95;margin:6px 0 0">${r.previous_day ? (better === 3 ? 'Sterker dan 4 weken geleden' : better ? `${better} van 3 beter` : 'Stabiel gebleven') : 'Je startpunt staat'}</h1>
        <p class="muted" style="margin:8px 0 0">${r.previous_day ? `Vergeleken met ${shortDate(r.previous_day)}.` : 'Over 4 weken zie je hoeveel sterker je bent geworden.'}</p></div>
      <section class="card soft" style="padding:10px 18px"><div class="list">${rows}</div></section>
      ${extrasHtml(r)}
      <div class="small muted" style="text-align:center">Volgende testdag: ${DAYS[nd.getDay()].toLowerCase()} ${nd.getDate()} ${MONTHS[nd.getMonth()]}</div>
      <div class="flow-bottom"><button class="btn big glass" id="home">Naar Vandaag</button></div>`;
    $('#home').onclick = endFlow;
    beep(988, 200); setTimeout(() => beep(1318, 300), 220);
  }

  // ---------- afronding: bevordering, records, mijlpalen, uitdaging ----------
  const MILESTONE_TEXT = { trainings: (v) => `${nl(v, 0)} trainingen`, reps: (v) => `${nl(v, 0)} herhalingen`, streak: (v) => `${v} dagen op rij` };
  function extrasHtml(s) {
    let out = '';
    if (s.promoted) out += `<section class="card promo">${insignia(s.promoted.index, 64)}<div><div class="eyebrow accent">Bevorderd</div>
      <div class="num" style="font-size:32px;text-transform:uppercase;line-height:1">${esc(s.promoted.name)}</div>
      <div class="small" style="color:#C9CDDA;margin-top:4px">${s.promoted.points} punten.${s.promoted.next ? ` Volgende rang: ${esc(s.promoted.next.name)} bij ${s.promoted.next.need}.` : ''}</div></div></section>`;
    if (s.records && s.records.length) out += `<section class="card"><div class="eyebrow">${s.records.length === 1 ? 'Nieuw record' : s.records.length + ' nieuwe records'}</div>
      ${s.records.map((r) => `<div class="item" style="align-items:center"><span class="grow">${esc(r.name)}</span><span class="num accent" style="font-size:24px">${r.value}${r.kind === 'time' ? ' s' : ''}</span><span class="small muted" style="width:64px">was ${r.was}${r.kind === 'time' ? ' s' : ''}</span></div>`).join('')}</section>`;
    (s.milestones || []).forEach((m) => {
      const badge = m.kind === 'reps' && m.value >= 1000 ? (m.value / 1000) + 'K' : m.value;
      out += `<section class="card row" style="gap:14px"><div class="mbadge">${badge}</div><div><div class="eyebrow">Mijlpaal</div><div class="num" style="font-size:22px;text-transform:uppercase">${MILESTONE_TEXT[m.kind](m.value)}</div></div></section>`;
    });
    const c = s.challenge;
    if (c && c.added) out += `<section class="card soft row" style="gap:12px"><span class="grow"><span class="eyebrow">Uitdaging ${c.month}</span><br>
      <span class="small">+${nl(c.added, 0)} ${esc(c.label)} vandaag · <b class="accent" style="font-weight:600">${nl(c.done, 0)} / ${nl(c.target, 0)}${c.reached ? ', gehaald!' : ''}</b></span></span>${bigRing(c.done / c.target, ACCENT, '', 48)}</section>`;
    return out;
  }

  // ---------- trainingskalender ----------
  let calMonth = null;
  async function drawCalendar(box) {
    calMonth = calMonth || isoDay(new Date()).slice(0, 7);
    let d;
    try { d = await api('api/kalender?maand=' + calMonth); } catch (e) { box.innerHTML = `<p class="small muted">${esc(e.message)}</p>`; return; }
    const [y, m] = calMonth.split('-').map(Number);
    const first = new Date(y, m - 1, 1), daysIn = new Date(y, m, 0).getDate();
    const lead = (first.getDay() + 6) % 7;
    const SHORT = { U: 'BOV', L: 'BEN', K: 'CORE', T: 'TEST' };
    const iso = (n) => `${calMonth}-${String(n).padStart(2, '0')}`;
    const cells = [];
    for (let k = 0; k < lead; k++) cells.push('<div class="cal-cell"></div>');
    for (let n = 1; n <= daysIn; n++) {
      const key = iso(n), t = d.days[key], col = (lead + n - 1) % 7;
      const left = t && col > 0 && n > 1 && d.days[iso(n - 1)], right = t && col < 6 && n < daysIn && d.days[iso(n + 1)];
      const band = left || right ? `<span class="cal-band" style="left:${left ? 0 : '50%'};right:${right ? 0 : '50%'}"></span>` : '';
      const isToday = key === d.today, plan = d.planned[key];
      let cls = 'cal-day', sub = '&nbsp;';
      if (t) { cls += ' done'; sub = SHORT[t.type] || ''; }
      else if (isToday) { cls += ' today'; sub = plan ? SHORT[plan.type] : ''; }
      else if (plan) { cls += ' plan'; sub = SHORT[plan.type]; }
      const label = t ? `${n} ${MONTHS_FULL[m - 1]}: ${t.name || 'training'}, ${t.reps} herhalingen` : plan ? `${n} ${MONTHS_FULL[m - 1]}: gepland ${plan.name}` : `${n} ${MONTHS_FULL[m - 1]}`;
      const inner = `${band}<span class="${cls}">${n}</span><span class="cal-sub${isToday ? ' accent' : ''}">${sub}</span>`;
      cells.push(t ? `<button class="cal-cell" data-day="${key}" aria-label="${label}">${inner}</button>` : `<div class="cal-cell" aria-label="${label}">${inner}</div>`);
    }
    const tot = d.totals, hrs = `${Math.floor(tot.seconds / 3600)}:${String(Math.round(tot.seconds % 3600 / 60)).padStart(2, '0')}`;
    const canPrev = d.first && calMonth > d.first.slice(0, 7), canNext = calMonth < isoDay(new Date()).slice(0, 7);
    box.innerHTML = `<div class="between">
        <button class="icon-btn" id="cal-prev" aria-label="Vorige maand"${canPrev ? '' : ' disabled'}>${ICON.chevL || '‹'}</button>
        <div style="text-align:center"><div class="eyebrow" style="font-size:13px">Trainingskalender</div><div class="num" style="font-size:24px;text-transform:uppercase">${esc(d.label)}</div></div>
        <button class="icon-btn" id="cal-next" aria-label="Volgende maand"${canNext ? '' : ' disabled'}>${ICON.chev}</button></div>
      <div class="cal-grid cal-head">${['MA', 'DI', 'WO', 'DO', 'VR', 'ZA', 'ZO'].map((x) => `<span>${x}</span>`).join('')}</div>
      <div class="cal-grid">${cells.join('')}</div>
      <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:12px">
        <div class="stat"><div class="num accent">${tot.trainings}</div><div>trainingen</div></div>
        <div class="stat"><div class="num">${nl(tot.reps, 0)}</div><div>herhalingen</div></div>
        <div class="stat"><div class="num">${hrs}</div><div>uur getraind</div></div></div>
      <div class="cal-legend"><span><b class="lg done"></b>getraind</span><span><b class="lg band"></b>reeks</span><span><b class="lg plan"></b>gepland</span></div>
      <div class="small muted" style="font-size:12px;margin-top:6px">Tik op een dag voor de details van die training.</div>`;
    const shift = (k) => { const dd = new Date(y, m - 1 + k, 1); calMonth = `${dd.getFullYear()}-${String(dd.getMonth() + 1).padStart(2, '0')}`; drawCalendar(box); };
    $('#cal-prev', box).onclick = () => canPrev && shift(-1);
    $('#cal-next', box).onclick = () => canNext && shift(1);
    box.querySelectorAll('[data-day]').forEach((b) => { b.onclick = () => daySheet(b.dataset.day); });
  }
  async function daySheet(day) {
    let d;
    try { d = await api('api/kalender/dag?datum=' + day); } catch (e) { toast(e.message); return; }
    const dd = parseDay(day);
    const html = d.sessions.map((s) => {
      const t = new Date(s.started);
      const rows = s.rows.map((r) => `<div class="item" style="align-items:center"><span class="grow">${esc(r.name)}</span>
        <span class="num" style="font-size:18px">${r.values.map((v) => r.kind === 'time' ? v + ' s' : v).join(' · ')}</span>
        ${r.record ? '<span class="pill">RECORD</span>' : '<span style="width:58px"></span>'}</div>`).join('');
      return `<div class="eyebrow" style="margin-top:4px">${DAYS_FULL[dd.getDay()]} ${dd.getDate()} ${MONTHS_FULL[dd.getMonth()]} · ${String(t.getHours()).padStart(2, '0')}:${String(t.getMinutes()).padStart(2, '0')}</div>
        <h2 class="h1" style="font-size:32px;margin:2px 0 0">${esc(s.name)}</h2>
        <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:12px">
          <div class="stat"><div class="num">${mmss(s.duration_s)}</div><div>minuten</div></div>
          <div class="stat"><div class="num">${s.reps}</div><div>herhalingen</div></div>
          <div class="stat"><div class="num${s.records ? ' accent' : ''}">${s.records}</div><div>${s.records === 1 ? 'record' : 'records'}</div></div></div>
        <div class="list" style="margin-top:10px">${rows}</div>
        <div class="small muted" style="font-size:12px;margin-top:8px">Niveau ${s.level}</div>`;
    }).join('<hr style="border:0;border-top:1px solid var(--line-2);margin:14px 0">');
    const sheet = openSheet(`<div class="between" style="align-items:flex-start"><span></span><button class="icon-btn" data-close aria-label="Sluiten">${ICON.close}</button></div>${html}`);
    sheet.querySelectorAll('[data-close]').forEach((x) => { x.onclick = closeSheet; });
  }

  // ---------- training-tab ----------
  async function renderTraining() {
    const d = await api('api/training');
    const levels = d.levels.map((l) => `
      <button class="item" data-level="${l.level}" style="all:unset;box-sizing:border-box;width:100%;display:flex;gap:12px;padding:10px 0;border-top:1px solid var(--line-2);cursor:pointer;align-items:center">
        <span class="num" style="font-size:24px;width:26px;color:${l.level === d.plan.level ? ACCENT : 'var(--muted)'}">${l.level}</span>
        <span style="flex:1"><span style="display:block">${esc(l.describe)}</span></span>
        ${l.level === d.plan.level ? '<span class="pill">HUIDIG</span>' : ''}
      </button>`).join('');

    const max = Math.max(20, ...d.balance.map((b) => b.sets));
    const balance = d.balance.map((b) => `
      <div class="bal"><div class="between" style="align-items:baseline"><span>${esc(b.name)}</span>
        <span class="num" style="font-size:17px">${b.sets} <span class="muted" style="font-size:13px">/ ${b.target} sets</span></span></div>
        <div class="bal-bar"><div style="width:${Math.min(100, b.sets / max * 100).toFixed(0)}%;background:${b.group === 'cardio' ? VIOLET : ACCENT};opacity:${b.sets >= b.target ? 1 : 0.55}"></div>
          <i style="left:${(b.target / max * 100).toFixed(0)}%"></i></div></div>`).join('');
    const upcoming = d.upcoming.map((u, i) => { const t = parseDay(u.day); return `
      <div class="day-row${i === 0 ? ' today' : ''}"><span class="eyebrow" style="width:26px;font-size:13px;${i === 0 ? 'color:var(--accent)' : ''}">${DAYS[t.getDay()].slice(0, 2)}</span>
        <span class="grow" style="font-size:15px">${esc(u.name)}</span><span class="small muted">${u.done ? 'gedaan ✓' : i === 0 ? 'vandaag' : ''}</span></div>`; }).join('');
    view.innerHTML = `
      ${tabHeader(`Niveau ${d.plan.level} · 3-daagse cyclus`, 'Training')}
      <section class="card">
        <div class="between" style="align-items:baseline"><div class="eyebrow">Balans afgelopen 7 dagen</div><span class="small muted">streep = doel</span></div>
        <div style="margin-top:4px">${balance}</div>
        <p class="small muted" style="margin:10px 0 0;line-height:1.45">Elke spiergroep minstens 2× per week en ongeveer 10 sets. Duwen en rug houden elkaar in evenwicht.</p>
      </section>
      <section class="card">
        <div class="between"><div class="eyebrow">${esc(d.plan.day_name)}</div><span class="pill">${d.plan.minutes} MIN · NIV. ${d.plan.level}</span></div>
        <p class="small muted" style="margin:6px 0 0">Tik op een oefening voor uitleg, of op ⇄ om zelf een andere te kiezen.</p>
        <div class="list" style="margin-top:6px">${d.plan.exercises.map((ex, i) => `<div class="item" style="align-items:center"><span class="n">${String(i + 1).padStart(2, '0')}</span><button class="grow" data-info="${esc(ex.key)}" style="all:unset;flex:1;cursor:pointer">${esc(ex.name)}<span class="small muted" style="display:block">${esc(d.groups[ex.group] || '')}</span></button><span class="val">${setsText(ex)}</span><button class="icon-btn" data-swap="${i}" aria-label="Wissel ${esc(ex.name)}" style="width:36px;height:36px;border-radius:11px">${ICON_SWAP}</button></div>`).join('')}</div>
        <button class="btn" id="start" style="margin-top:12px">Start training</button>
      </section>
      <section class="card soft"><div class="eyebrow" style="margin-bottom:6px">Komende dagen</div>${upcoming}</section>
      <section class="card soft"><div class="eyebrow">Alle oefeningen</div>
        <p class="small muted" style="margin:6px 0 8px">${Object.values(d.library).reduce((a, l) => a + l.length, 0)} oefeningen zonder hulpmiddelen, uit de trainingsprogramma's van het Amerikaanse leger en de mariniers. Tik op een oefening voor uitleg en animatie.</p>
        ${Object.entries(d.library).map(([g, list]) => `<details style="border-top:1px solid var(--line-2);padding:8px 0"><summary style="cursor:pointer">${esc(d.groups[g])} <span class="muted small">(${list.length})</span></summary>
          <div class="list" style="margin-top:6px">${list.map((e) => `<button class="item" data-info="${esc(e.key)}" style="all:unset;box-sizing:border-box;width:100%;display:flex;gap:12px;padding:9px 0;border-top:1px solid var(--line-2);cursor:pointer;align-items:center"><span class="grow">${esc(e.name)}${e.jump ? ' <span class="tag jump" style="margin-left:4px">springt</span>' : ''}</span><span class="val">${'●'.repeat(e.level)}${'○'.repeat(5 - e.level)}</span><span class="muted" aria-hidden="true">›</span></button>`).join('')}</div></details>`).join('')}
      </section>
      <section class="card soft"><div class="eyebrow">Niveaus</div><p class="small muted" style="margin:6px 0 4px">Tik om van niveau te wisselen.</p>${levels}</section>
      <section class="card" id="cal"><p class="small muted">Laden…</p></section>`;
    drawCalendar($('#cal'));
    $('#start').onclick = startWorkout;
    const lib = {};
    Object.entries(d.library).forEach(([g, list]) => list.forEach((e) => { lib[e.key] = Object.assign({ group: g }, e); }));
    const inPlan = {};
    d.plan.exercises.forEach((e) => { inPlan[e.key] = e; });
    view.querySelectorAll('[data-info]').forEach((b) => {
      b.onclick = () => showExercise(lib[b.dataset.info], d.groups, inPlan[b.dataset.info]);
    });
    view.querySelectorAll('[data-swap]').forEach((b) => {
      b.onclick = () => swapSheet(+b.dataset.swap, () => renderTraining());
    });
    view.querySelectorAll('[data-level]').forEach((b) => {
      b.onclick = async () => { await api('api/niveau', { level: +b.dataset.level }); toast(`Niveau ${b.dataset.level} gekozen`); renderTraining(); };
    });
  }

  // ---------- uitleg van één oefening ----------
  function showExercise(e, groups, planned) {
    if (!e) return;
    closeSheet();
    const unit = e.kind === 'time' ? ' s' : '';
    const goal = planned
      ? `Vandaag: ${setsText(planned)}${planned.kind === 'time' ? '' : ' herhalingen'}`
      : `Doel op jouw niveau: ${e.target}${unit}${e.kind === 'time' ? '' : ' herhalingen'} per set${e.per_side ? ', per kant' : ''}`;
    const sheet = document.createElement('div');
    sheet.id = 'sheet';
    sheet.className = 'sheet';
    sheet.innerHTML = `
      <div class="sheet-back" data-close></div>
      <div class="sheet-card card" role="dialog" aria-modal="true" aria-labelledby="sheet-title">
        <div class="between" style="align-items:flex-start">
          <div><div class="eyebrow">${esc(groups[e.group] || '')} · moeilijkheid ${'●'.repeat(e.level)}${'○'.repeat(5 - e.level)}</div>
            <h2 id="sheet-title" class="h1" style="font-size:${e.name.length > 16 ? 32 : 40}px;margin:4px 0 0">${esc(e.name)}</h2></div>
          <button class="icon-btn" data-close aria-label="Sluiten">${ICON.close}</button>
        </div>
        <div class="figure" style="margin-top:14px">${Figures.render(e.key, { still: reduced, label: 'Animatie: ' + e.name })}</div>
        <p style="font-size:16px;line-height:1.5;margin:14px 0 0">${esc(e.tip)}</p>
        <div class="pill" style="display:inline-block;margin-top:12px;text-transform:none;letter-spacing:0;font-family:var(--body);font-size:14px;font-weight:500;padding:6px 12px">${esc(goal)}</div>
      </div>`;
    document.body.appendChild(sheet);
    sheet.querySelectorAll('[data-close]').forEach((x) => { x.onclick = closeSheet; });
    document.addEventListener('keydown', sheetKey);
    $('.sheet-card [data-close]', sheet).focus();
  }
  function sheetKey(ev) { if (ev.key === 'Escape') closeSheet(); }
  function closeSheet() {
    const s = $('#sheet');
    if (s) s.remove();
    document.removeEventListener('keydown', sheetKey);
  }
  window.addEventListener('hashchange', closeSheet);

  // ---------- hulpfuncties ----------
  const shortDate = (iso) => { const t = parseDay(iso); return `${t.getDate()} ${MONTHS[t.getMonth()]}`; };
  function isoDay(t) { return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, '0')}-${String(t.getDate()).padStart(2, '0')}`; }

  function openSheet(html, tag = 'div') {
    closeSheet();
    const sheet = document.createElement('div');
    sheet.id = 'sheet';
    sheet.className = 'sheet';
    sheet.innerHTML = `<div class="sheet-back" data-close></div><${tag} class="sheet-card card" role="dialog" aria-modal="true" aria-labelledby="sheet-title" id="sheet-card">${html}</${tag}>`;
    document.body.appendChild(sheet);
    sheet.querySelectorAll('[data-close]').forEach((x) => { x.onclick = closeSheet; });
    document.addEventListener('keydown', sheetKey);
    return sheet;
  }

  // ---------- kaarten ----------
  /** Ring met inhoud in het midden (reeks bij training, stappendoel bij beweging). */
  function bigRing(pct, color, inner, size = 88) {
    const st = 9, r = (size - st) / 2, c = 2 * Math.PI * r;
    return `<div class="bigring" style="width:${size}px;height:${size}px"><svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-hidden="true">
      <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="rgba(255,255,255,0.1)" stroke-width="${st}"/>
      <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${color}" stroke-width="${st}" stroke-linecap="round" stroke-dasharray="${(c * Math.max(0, Math.min(1, pct))).toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 ${size / 2} ${size / 2})"/></svg>
      <div class="bigring-in">${inner}</div></div>`;
  }
  const gearBtn = () => `<a class="icon-btn" href="#instellingen" aria-label="Instellingen">${ICON.gear}</a>`;
  const tabHeader = (eyebrow, title, extra = '') => `<header class="between" style="align-items:flex-start"><div><div class="eyebrow">${eyebrow}</div><h1 class="h1">${title}</h1></div><div class="row" style="gap:8px">${extra}${gearBtn()}</div></header>`;
  function cardHead(title, link, href) {
    return `<div class="between" style="min-height:28px"><h2 class="eyebrow" style="margin:0">${title}</h2>${link ? `<a class="link accent" href="${href}" style="padding-right:0">${link} ${ICON.chev}</a>` : ''}</div>`;
  }

  // ---------- instellingen ----------
  const SENSORS = [['weight', 'Gewicht', 'kg'], ['bodyfat', 'Vetpercentage', '%']];
  async function renderSettings() {
    const d = await api('api/instellingen');
    const r = d.reminder;
    const devOptions = d.devices.length
      ? d.devices.map((x) => `<option value="${esc(x)}" ${x === r.device ? 'selected' : ''}>${esc(x.replace('mobile_app_', '').replace(/_/g, ' '))}</option>`).join('')
      : '<option value="">Geen apparaten gevonden</option>';
    const ss = d.sensor_status;
    const sensorField = (kind, label, unit) => {
      const opts = d.sensor_options[kind] || [];
      const cur = d.sensors[kind] || '';
      const last = ss && ss.last && ss.last[kind];
      const options = ['<option value="">Niet gekoppeld</option>']
        .concat(opts.map((o) => `<option value="${esc(o.entity_id)}" ${o.entity_id === cur ? 'selected' : ''}>${esc(o.name)}${o.unit ? ' (' + esc(o.unit) + ')' : ''}</option>`));
      if (cur && !opts.some((o) => o.entity_id === cur)) options.push(`<option value="${esc(cur)}" selected>${esc(cur)}</option>`);
      return `<div class="field" style="border-top:1px solid var(--line-2);margin-top:10px"><label for="sens-${kind}"><span style="display:block">${label}</span>
        <span class="small muted">${last ? nl(last.value) + ' ' + unit + ' · ' + fmtAt(last.at) : 'Geen meting'}</span></label>
        <select id="sens-${kind}" class="input" style="max-width:200px">${options.join('')}</select></div>
        <div class="small muted" style="font-size:12px;margin-top:-6px;word-break:break-all">${cur ? esc(cur) : ''}</div>`;
    };
    const fmtAt = (s) => { const t = new Date(s); return `${t.getDate()} ${MONTHS[t.getMonth()]} ${t.getHours()}:${String(t.getMinutes()).padStart(2, '0')}`; };

    view.innerHTML = `
      <header class="row"><a class="icon-btn" href="#vandaag" aria-label="Terug">${ICON.back}</a><h1 class="h1" style="font-size:36px;margin:0">Instellingen</h1></header>
      ${d.demo ? '<div class="card highlight small">Demomodus staat aan: je ziet nepgegevens in een aparte database.</div>' : ''}
      ${d.ha_error ? `<div class="card small" style="border-color:rgba(255,120,120,.5);background:rgba(255,90,90,.1)"><strong>Geen verbinding met Home Assistant.</strong><br><span class="muted">${esc(d.ha_error)}</span></div>` : ''}
      <div class="eyebrow" style="margin-top:6px">Training</div>
      <section class="card" style="padding:4px 18px">
        <div class="field"><div><div class="label">Niveau</div><div class="small muted">${d.minutes} min · 6 oefeningen</div></div>
          <div class="stepper"><button id="lv-down" aria-label="Niveau omlaag">−</button><span class="num accent" style="width:36px;text-align:center;font-size:26px">${d.level}</span><button id="lv-up" aria-label="Niveau omhoog">+</button></div></div>
        <div class="field"><label for="quietb">Stille training automatisch</label>
          <select id="quietb" class="input"><option value="" ${!d.quiet_before ? 'selected' : ''}>Uit</option>${['06:30', '07:00', '07:30', '08:00', '08:30', '09:00'].map((t) => `<option value="${t}" ${t === d.quiet_before ? 'selected' : ''}>vóór ${t}</option>`).join('')}</select></div>
        <div class="field"><label for="rest">Rust tussen sets</label>
          <select id="rest" class="input">${[20, 30, 45, 60, 90].map((s) => `<option value="${s}" ${s === d.rest_s ? 'selected' : ''}>${s} s</option>`).join('')}</select></div>
      </section>

      <div class="eyebrow" style="margin-top:10px">Herinnering</div>
      <section class="card" style="padding:4px 18px">
        <div class="field"><label for="rem-on"><span style="display:block">Herinner me</span><span class="small muted">Alleen als ik nog niet getraind heb</span></label>
          <span class="switch"><input type="checkbox" id="rem-on" ${r.enabled ? 'checked' : ''}><span></span></span></div>
        <div class="field"><label for="rem-time">Tijd</label><input id="rem-time" type="time" class="input" value="${esc(r.time)}"></div>
        <div class="field"><label for="rem-dev">Apparaat</label><select id="rem-dev" class="input" style="max-width:190px">${devOptions}</select></div>
        <div style="padding:0 0 12px"><button class="chip" id="test">Testmelding sturen</button></div>
      </section>

      <div class="eyebrow" style="margin-top:10px">Apple Gezondheid</div>
      <section class="card" style="padding:4px 18px">
        <div style="padding:14px 0">
          <div style="font-size:16px">Sensoren uit de Companion-app</div>
          <div class="small muted" style="margin-top:2px">Nieuwe metingen komen automatisch binnen via Home Assistant.</div>
          ${SENSORS.map(([k, l, u]) => sensorField(k, l, u)).join('')}
          <div class="row small muted" style="gap:8px;margin-top:10px"><span style="width:8px;height:8px;border-radius:50%;background:${ss ? ACCENT : 'var(--muted)'}"></span>${ss ? `Bijgewerkt ${fmtAt(ss.at)}${ss.new ? ' · ' + ss.new + ' nieuw' : ''}` : 'Nog niet bijgewerkt'}</div>
          <button class="chip" id="sens-sync" style="margin-top:10px">Nu bijwerken</button>
        </div>
      </section>

      <div class="eyebrow" style="margin-top:10px">Doelgewicht</div>
      <section class="card" style="padding:4px 18px">
        <div class="field"><label for="goal"><span style="display:block">Doelgewicht</span><span class="small muted">Leeg laten als je geen doel wilt</span></label>
          <span class="row" style="gap:6px"><input id="goal" class="input" inputmode="decimal" style="width:84px;text-align:right" placeholder="–" value="${d.weight_goal == null ? '' : nl(d.weight_goal)}"><span class="muted">kg</span></span></div>
        <p class="small muted" style="margin:0 0 14px">Op Vandaag zie je hoeveel je nog te gaan hebt en, op basis van de laatste 8 weken, wanneer je het ongeveer haalt.</p>
      </section>

      <div class="eyebrow" style="margin-top:10px">Metingen</div>
      <section class="card" style="padding:14px 18px">
        <div class="small muted">Eén regel per weging, nieuwste bovenaan. Verberg een foute weging; die telt dan niet meer mee.</div>
        <div id="meas" style="margin-top:8px"><p class="small muted">Laden…</p></div>
        <button class="chip" id="meas-more" style="width:100%;height:44px;margin-top:6px;justify-content:center;display:none"></button>
        <div class="small muted" id="meas-total" style="text-align:center;font-size:12px;margin-top:8px"></div>
      </section>
      <p class="small muted" style="text-align:center;font-size:12px">Fit ${esc(d.version)}</p>`;

    const save = async (patch) => { try { await api('api/instellingen', patch); toast('Opgeslagen'); } catch (e) { toast(e.message); } };
    $('#lv-down').onclick = async () => { await save({ level: d.level - 1 }); renderSettings(); };
    $('#lv-up').onclick = async () => { await save({ level: d.level + 1 }); renderSettings(); };
    $('#rest').onchange = (e) => save({ rest_s: +e.target.value });
    $('#goal').onchange = (e) => save({ weight_goal: e.target.value.trim() });
    $('#quietb').onchange = (e) => save({ quiet_before: e.target.value });
    $('#rem-on').onchange = (e) => save({ reminder: { enabled: e.target.checked, device: $('#rem-dev').value } });
    $('#rem-time').onchange = (e) => save({ reminder: { time: e.target.value } });
    $('#rem-dev').onchange = (e) => save({ reminder: { device: e.target.value } });
    $('#test').onclick = async () => { try { await api('api/meldingen/test', { device: $('#rem-dev').value }); toast('Testmelding verstuurd'); } catch (e) { toast(e.message); } };
    SENSORS.forEach(([k]) => {
      $('#sens-' + k).onchange = async (e) => { await save({ sensors: { [k]: e.target.value } }); renderSettings(); };
    });
    $('#sens-sync').onclick = async () => {
      try { const r = await api('api/sensoren/bijwerken', {}); toast(r.new ? `${r.new} nieuwe metingen` : 'Alles is al bijgewerkt'); renderSettings(); } catch (e) { toast(e.message); }
    };
    loadWeighings(6);
  }

  const WD = ['zo', 'ma', 'di', 'wo', 'do', 'vr', 'za'];
  /** Metingen: één regel per weging (gewicht + vet), nieuwste eerst, per 6 meer. */
  async function loadWeighings(limit) {
    const box = $('#meas');
    if (!box) return;
    let d;
    try { d = await api(`api/wegingen?offset=0&limit=${limit}`); } catch (e) { box.innerHTML = `<p class="small muted">${esc(e.message)}</p>`; return; }
    if (!d.items.length) { box.innerHTML = '<p class="small muted">Nog geen metingen.</p>'; return; }
    const val = (p, unit, color) => p ? `<span class="num" style="font-size:22px;color:${color}${p.status === 'verborgen' ? ';text-decoration:line-through' : ''}">${nl(p.value)} <span class="muted" style="font-size:12px">${unit}</span></span>` : '';
    box.innerHTML = d.items.map((m, i) => {
      const day = parseDay(m.day), off = m.status === 'afwijkend';
      const tag = off ? '<span class="pill" style="background:rgba(255,170,60,.15);color:#FFB347">AFWIJKEND</span>' : m.status === 'verborgen' ? '<span class="pill grey">VERBORGEN</span>' : '';
      const to = m.status === 'ok' ? 'verborgen' : 'ok';
      const label = m.status === 'ok' ? 'Verberg' : off ? 'Goedkeuren' : 'Herstel';
      return `<div class="weigh${m.status === 'verborgen' ? ' hidden' : ''}">
        <div class="weigh-when"><div style="font-size:14px;font-weight:600">${WD[day.getDay()]} ${day.getDate()} ${MONTHS[day.getMonth()]}</div><div class="small muted" style="font-size:12px">${m.time}</div></div>
        <div class="weigh-vals">${val(m.weight, 'KG', off ? '#FFB347' : ACCENT)}${val(m.bodyfat, '%', VIOLET)}${tag}</div>
        <button class="chip" data-wi="${i}" data-to="${to}" style="height:34px;padding:0 12px">${label}</button></div>`;
    }).join('');
    box.querySelectorAll('[data-wi]').forEach((b) => {
      b.onclick = async () => {
        const m = d.items[+b.dataset.wi];
        try {
          for (const [type, p] of [['weight', m.weight], ['bodyfat', m.bodyfat]]) {
            if (p) await api('api/metingen/status', { type, ts: p.ts, value: p.value, status: b.dataset.to });
          }
          loadWeighings(limit); toast('Bijgewerkt');
        } catch (e) { toast(e.message); }
      };
    });
    const more = $('#meas-more'), left = d.total - d.items.length;
    more.style.display = left > 0 ? '' : 'none';
    more.textContent = `Toon ${Math.min(6, left)} oudere ${Math.min(6, left) === 1 ? 'weging' : 'wegingen'}`;
    more.onclick = () => loadWeighings(limit + 6);
    $('#meas-total').textContent = d.first_day ? `${d.total} ${d.total === 1 ? 'weging' : 'wegingen'} sinds ${shortDate(d.first_day)} ${d.first_day.slice(0, 4)}` : '';
  }

  // ---------- training-flow ----------
  let audio;
  function beep(freq = 1000, ms = 140, vol = 0.5) {
    if (!audio) return;
    try { if (audio.state === 'suspended') audio.resume(); } catch { /* */ }
    const t = audio.currentTime, o = audio.createOscillator(), g = audio.createGain();
    o.type = 'square';
    o.frequency.value = freq; o.connect(g); g.connect(audio.destination);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol * 0.35, t + 0.01);
    g.gain.setValueAtTime(vol * 0.35, t + ms / 1000 - 0.03);
    g.gain.exponentialRampToValueAtTime(0.0001, t + ms / 1000);
    o.start(t); o.stop(t + ms / 1000 + 0.02);
  }
  /** Aftellen: vanaf 5 s elke seconde een kort piepje, bij 0 een lange piep. */
  function countdown() {
    let last = null;
    return (left) => {
      const sec = Math.ceil(left - 0.001);
      if (sec === last) return;
      if (last !== null && sec < last) {
        if (sec >= 1 && sec <= 5) beep(1000, 140);
        else if (sec <= 0 && last > 0) beep(1400, 800);
      }
      last = sec;
    };
  }
  /** Een knop die na een tik even niets doet, zodat een dubbele tik geen set overslaat. */
  function guard(el, fn, wait = 0) {
    const ready = Date.now() + wait;
    el.onclick = (ev) => {
      if (Date.now() < ready || el.dataset.busy) return;
      el.dataset.busy = '1';
      el.classList.add('busy');
      Promise.resolve(fn(ev)).finally(() => { setTimeout(() => { delete el.dataset.busy; el.classList.remove('busy'); }, 400); });
    };
  }
  // sets bewaren op de achtergrond, zodat het scherm direct doorgaat
  const saveQueue = [];
  let saving = false;
  async function flushSets() {
    if (saving) return;
    saving = true;
    while (saveQueue.length) {
      try { await api('api/training/set', saveQueue[0]); saveQueue.shift(); }
      catch (e) { toast('Opslaan mislukt, ik probeer het opnieuw'); await new Promise((r) => setTimeout(r, 3000)); }
    }
    saving = false;
  }

  async function startWorkout() {
    try {
      audio = audio || new (window.AudioContext || window.webkitAudioContext)();
      audio.resume && audio.resume();
    } catch { audio = null; }
    const res = await api('api/training/start', {});
    flow = { sid: res.id, plan: res.plan, i: 0, s: 1, started: Date.now(), done: {}, tick: null, wake: null };
    try { flow.wake = await navigator.wakeLock?.request('screen'); } catch { /* niet ondersteund */ }
    document.body.classList.add('in-flow');
    view.classList.add('flow');
    renderWork();
  }

  function stopTimers() {
    if (!flow) return;
    if (flow.tick) { clearInterval(flow.tick); flow.tick = null; }
    if (flow.raf) { cancelAnimationFrame(flow.raf); flow.raf = null; }
  }

  function endFlow() {
    stopTimers();
    try { flow && flow.wake && flow.wake.release(); } catch { /* */ }
    flow = null;
    document.body.classList.remove('in-flow');
    location.hash = '#vandaag';
    route();
  }

  function topBar() {
    const n = flow.plan.exercises.length;
    const seg = flow.plan.exercises.map((_, k) => `<div class="${k <= flow.i ? 'on' : ''}"></div>`).join('');
    // onder elk streepje een stilstaand figuurtje van die oefening: klaar (groen, gedimd), bezig (kader), nog te doen (grijs)
    const figs = flow.plan.exercises.map((e, k) => {
      const st = k < flow.i ? 'done' : k === flow.i ? 'now' : 'todo';
      const ink = st === 'done' ? ACCENT : st === 'now' ? '#F2F4FA' : '#A3A9BC';
      return `<span class="tf ${st}" role="listitem" title="${esc(e.name)}">${Figures.render(e.key, { still: true, tight: true, aspect: 40 / 26, ink, accent: 'transparent', label: (st === 'now' ? 'Nu: ' : '') + e.name })}</span>`;
    }).join('');
    return `<header class="row" style="align-items:flex-start">
      <button class="icon-btn" id="quit" aria-label="Training stoppen">${ICON.close}</button>
      <div style="flex:1"><div class="eyebrow" style="font-size:13px">Oefening ${Math.min(flow.i + 1, n)} van ${n} · <span id="elapsed">${mono(mmss((Date.now() - flow.started) / 1000))}</span></div>
        <div class="segments" style="grid-template-columns:repeat(${n},minmax(0,1fr))">${seg}</div>
        <div class="topfigs" role="list" aria-label="Oefeningen van vandaag" style="grid-template-columns:repeat(${n},minmax(0,1fr))">${figs}</div></div></header>`;
  }

  function bindTop() {
    $('#quit').onclick = () => { if (confirm('Training stoppen? Je sets tot nu toe blijven bewaard.')) endFlow(); };
  }

  function updateElapsed() { const el = $('#elapsed'); if (el) el.innerHTML = mono(mmss((Date.now() - flow.started) / 1000)); }

  function renderWork() {
    stopTimers();
    const ex = flow.plan.exercises[flow.i];
    const doneHere = flow.done[ex.key] || [];
    const media = ex.video
      ? `<video src="${esc(ex.video)}" autoplay muted loop playsinline aria-label="Video: ${esc(ex.name)}"></video>`
      : Figures.render(ex.key, { still: reduced, label: 'Animatie: ' + ex.name });
    const isTime = ex.kind === 'time';
    const TC = (2 * Math.PI * 80).toFixed(2);
    let value = isTime ? 0 : (ex.previous && ex.previous[flow.s - 1]) || ex.target;
    value = Math.max(value, isTime ? 0 : ex.target);
    let running = false, t0 = 0;

    const chips = ex.previous ? `<span class="pill grey" style="text-transform:none;letter-spacing:0;font-family:var(--body);font-weight:500;font-size:14px;padding:6px 12px">Vorige keer: ${ex.previous.join(' · ')}${isTime ? ' s' : ''}</span>` : '';
    // één blokje per set: klaar (vinkje + je aantal), bezig (groen), nog te doen (doel)
    const unit = isTime ? ' s' : '×';
    const setBlocks = Array.from({ length: ex.sets }, (_, k) => {
      const n = k + 1;
      if (k < doneHere.length) return `<div class="set done" role="listitem"><span class="row" style="gap:3px">${ICON.check}<b>${doneHere[k]}${isTime ? ' s' : ''}</b></span><small>set ${n} klaar</small></div>`;
      if (n === flow.s) return `<div class="set now" role="listitem" aria-current="step"><b>${ex.target}${unit}</b><small>set ${n} · nu</small></div>`;
      return `<div class="set" role="listitem"><b>${ex.target}${unit}</b><small>set ${n}</small></div>`;
    }).join('');

    view.innerHTML = `${topBar()}
      <div style="margin-top:6px">
        <h1 class="h1" style="font-size:${ex.name.length > 16 ? 38 : ex.name.length > 11 ? 46 : 56}px;line-height:.95;margin:2px 0 0">${esc(ex.name)}</h1>
        <p class="muted" style="font-size:15px;line-height:1.45;margin:8px 0 0">${esc(ex.tip)}</p>
      </div>
      <div class="sets" role="list" aria-label="${ex.sets} sets, set ${flow.s} is bezig">${setBlocks}</div>
      <div class="figure${isTime ? ' short' : ''}">${media}</div>
      <section class="card" style="text-align:center;padding:20px">
        <div class="eyebrow" style="font-size:13px">${isTime ? `Tijd · doel ${ex.target} s` : `Herhalingen · doel ${ex.target}`}${ex.per_side ? ' per kant' : ''}</div>
        ${isTime
          ? `<div class="tring" role="timer"><svg viewBox="0 0 180 180" aria-hidden="true"><circle cx="90" cy="90" r="80" fill="rgba(255,255,255,0.04)" stroke="rgba(255,255,255,0.1)" stroke-width="11"/><circle id="tarc" cx="90" cy="90" r="80" fill="none" stroke="${ACCENT}" stroke-width="11" stroke-linecap="round" stroke-dasharray="${TC} ${TC}" stroke-dashoffset="0" transform="rotate(-90 90 90)"/></svg>
              <div class="tring-in"><div class="num" id="val">${mono(mmss(ex.target))}</div><div class="small muted">van ${mmss(ex.target)}</div></div></div>`
          : `<div class="counter"><button id="dec" aria-label="Eén minder">${ICON.minus}</button><div class="num" id="val">${value}</div><button id="inc" aria-label="Eén meer">${ICON.plus}</button></div>`}
        <div class="row" style="justify-content:center;flex-wrap:wrap;gap:8px;margin-top:14px">${chips}</div>
      </section>
      <div class="flow-bottom">
        <button class="btn big" id="main">${isTime ? 'Start timer' : `Set ${flow.s} klaar`}</button>
        <div class="row" style="gap:4px">
          ${flow.s === 1 && !doneHere.length ? `<button class="link" id="swap">${ICON_SWAP} Wissel</button><span class="muted">·</span>` : ''}
          <button class="link" id="skip">Overslaan</button>
        </div>
      </div>`;
    bindTop();
    flow.tick = setInterval(updateElapsed, 1000);

    if (!isTime) {
      const show = () => { $('#val').textContent = value; };
      $('#dec').onclick = () => { value = Math.max(0, value - 1); show(); };
      $('#inc').onclick = () => { value += 1; show(); };
      guard($('#main'), () => completeSet(ex, value), 700);
    } else {
      guard($('#main'), () => {
        if (!running) {
          running = true; t0 = Date.now();
          $('#main').textContent = `Set ${flow.s} klaar`;
          clearInterval(flow.tick);
          const cd = countdown();
          flow.tick = setInterval(() => {
            updateElapsed();
            const el = (Date.now() - t0) / 1000, left = ex.target - el;
            $('#val').innerHTML = mono(left > 0 ? mmss(Math.ceil(left)) : '+' + Math.floor(-left) + ' s');
            $('#val').style.color = left > 0 ? '' : ACCENT;
            $('#tarc').setAttribute('stroke-dashoffset', left > 0 ? (TC * (1 - left / ex.target)).toFixed(2) : 0);
            cd(left);
          }, 100);
          return new Promise((r) => setTimeout(r, 1000)); // niet per ongeluk meteen 'Klaar'
        }
        return completeSet(ex, Math.round((Date.now() - t0) / 1000));
      }, 700);
    }
    guard($('#skip'), () => { flow.i += 1; flow.s = 1; next(true); }, 700);
    const sw = $('#swap');
    if (sw) sw.onclick = () => swapSheet(flow.i, (plan) => {
      flow.plan.exercises[flow.i] = plan.exercises[flow.i];
      renderWork();
    });
  }

  function completeSet(ex, value) {
    stopTimers();
    saveQueue.push({ session_id: flow.sid, exercise: ex.key, set_no: flow.s, value });
    flushSets();
    (flow.done[ex.key] = flow.done[ex.key] || []).push(value);
    if (flow.s < ex.sets) flow.s += 1; else { flow.i += 1; flow.s = 1; }
    next(false);
  }

  function next(skipped) {
    if (flow.i >= flow.plan.exercises.length) return finishWorkout();
    if (skipped) return renderWork();
    renderRest();
  }

  function renderRest() {
    stopTimers();
    const ex = flow.plan.exercises[flow.i];
    let total = flow.plan.rest_s, end = Date.now() + total * 1000, cd = countdown(), over = false;
    const C = 2 * Math.PI * 118;
    view.innerHTML = `${topBar()}
      <div style="display:flex;flex-direction:column;align-items:center;margin-top:24px">
        <div class="eyebrow accent" style="font-size:18px;letter-spacing:.3em">Rust</div>
        <svg width="260" height="260" viewBox="0 0 270 270" style="margin-top:14px" role="timer" aria-live="off">
          <circle cx="135" cy="135" r="118" fill="rgba(255,255,255,0.04)" stroke="rgba(255,255,255,0.1)" stroke-width="14"/>
          <circle id="arc" cx="135" cy="135" r="118" fill="none" stroke="${ACCENT}" stroke-width="14" stroke-linecap="round" stroke-dasharray="${C} ${C}" transform="rotate(-90 135 135)"/>
          <text id="left" y="160" text-anchor="middle" font-family="Barlow Condensed, sans-serif" font-size="96" font-weight="800" fill="#F2F4FA">${svgMono(mmss(total), 135, 50)}</text>
          <text x="135" y="192" text-anchor="middle" font-family="Barlow, sans-serif" font-size="14" fill="#A3A9BC" id="of">van ${mmss(total)}</text>
        </svg>
        <div class="row" style="margin-top:16px;gap:10px">
          <button class="chip" id="less" style="height:44px;padding:0 18px">−15 s</button>
          <button class="chip" id="more" style="height:44px;padding:0 18px">+15 s</button>
        </div>
      </div>
      <section class="card row next-card" style="margin-top:8px">
        <div class="minifig">${ex.video ? `<video src="${esc(ex.video)}" autoplay muted loop playsinline aria-hidden="true"></video>` : Figures.render(ex.key, { still: reduced, tight: true, aspect: 132 / 82, label: 'Animatie: ' + ex.name })}</div>
        <div style="flex:1;min-width:0"><div class="eyebrow" style="font-size:12px">Volgende</div>
          <div class="num" style="font-size:24px;text-transform:uppercase;line-height:1.05;margin-top:2px">${esc(ex.name)}</div>
          <div class="small muted" style="margin-top:4px">${ex.sets} ${ex.sets === 1 ? 'set' : 'sets'} × ${ex.kind === 'time' ? ex.target + ' s' : ex.target}${ex.per_side ? ' per kant' : ''} · set ${flow.s}</div>
          <div class="row" style="gap:4px;margin-top:8px" aria-hidden="true">${Array.from({ length: ex.sets }, (_, k) => `<span class="setdot${k + 1 < flow.s ? ' past' : k + 1 === flow.s ? ' on' : ''}"></span>`).join('')}</div></div>
      </section>
      <div class="flow-bottom">
        <button class="btn big ghost" id="skiprest">Rust overslaan</button>
      </div>`;
    bindTop();
    const arc = $('#arc');
    arc.setAttribute('stroke-dasharray', `${C} ${C}`);
    // de cirkel loopt elk beeldframe mee (vloeiend), tekst en piepjes 10× per seconde
    const draw = () => {
      if (!flow || !document.body.contains(arc)) return;
      const left = Math.max(0, (end - Date.now()) / 1000);
      arc.setAttribute('stroke-dashoffset', (C * (1 - left / total)).toFixed(2));
      flow.raf = requestAnimationFrame(draw);
    };
    flow.raf = requestAnimationFrame(draw);
    const tick = () => {
      updateElapsed();
      const left = Math.max(0, (end - Date.now()) / 1000);
      $('#left').innerHTML = svgMono(mmss(Math.ceil(left)), 135, 50);
      cd(left);
      if (left <= 0 && !over) { over = true; renderWork(); }
    };
    flow.tick = setInterval(tick, 100);
    const adjust = (s) => { end += s * 1000; total = Math.max(5, total + s); $('#of').textContent = 'van ' + mmss(total); cd = countdown(); };
    $('#less').onclick = () => adjust(-15);
    $('#more').onclick = () => adjust(15);
    guard($('#skiprest'), () => renderWork(), 700);
  }

  async function finishWorkout() {
    stopTimers();
    for (let t = 0; (saveQueue.length || saving) && t < 100; t++) await new Promise((r) => setTimeout(r, 200));
    let s;
    try { s = await api('api/training/klaar', { session_id: flow.sid }); } catch (e) { toast(e.message); return endFlow(); }
    const sg = s.suggestion;
    const rows = s.rows.map((r) => {
      const diff = r.diff == null ? '' : r.diff === 0 ? '=' : signed(r.diff, 0) + (r.kind === 'time' ? ' s' : '');
      return `<div class="item"><span class="grow">${esc(r.name)}</span><span class="val" style="text-align:right">${esc(r.text)}</span><span style="width:46px;text-align:right" class="${r.diff > 0 ? 'accent' : 'muted'}">${diff}</span></div>`;
    }).join('');
    const toLongest = s.streak >= s.longest ? 'Je langste reeks ooit!' : `Nog ${s.longest - s.streak} tot je langste reeks`;
    view.innerHTML = `
      <div style="text-align:center;margin-top:16px">
        <div class="eyebrow accent" style="font-size:15px;letter-spacing:.2em">Training voltooid</div>
        <div class="num" style="font-size:112px;line-height:1;margin-top:4px">${s.streak}</div>
        <div class="num" style="font-size:20px;letter-spacing:.12em;text-transform:uppercase">${s.streak === 1 ? 'dag' : 'dagen'} op rij</div>
        <div class="muted" style="font-size:14px;margin-top:4px">${toLongest}</div>
      </div>
      <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px">
        <div class="card" style="padding:12px;text-align:center;border-radius:20px"><div class="num" style="font-size:28px">${mmss(s.duration_s)}</div><div class="small muted" style="font-size:12px">minuten</div></div>
        <div class="card" style="padding:12px;text-align:center;border-radius:20px"><div class="num" style="font-size:28px">${s.reps}</div><div class="small muted" style="font-size:12px">herhalingen</div></div>
        <div class="card" style="padding:12px;text-align:center;border-radius:20px"><div class="num ${s.reps_diff > 0 ? 'accent' : ''}" style="font-size:28px">${s.reps_diff == null ? '–' : s.reps_diff === 0 ? '=' : signed(s.reps_diff, 0)}</div><div class="small muted" style="font-size:12px">t.o.v. vorige</div></div>
      </div>
      ${extrasHtml(s)}
      <section class="card soft" style="padding:14px 18px"><div class="list">${rows}</div></section>
      ${sg ? `<section class="card highlight" id="sugg">
        <div class="num" style="font-size:20px;text-transform:uppercase;letter-spacing:.04em">Klaar voor niveau ${sg.level}?</div>
        <p style="font-size:14px;color:#C9CEDC;margin:4px 0 0;line-height:1.4">Je haalde alle doelen van je niveau nu ${sg.count} keer op rij. Niveau ${sg.level}: ${esc(sg.describe)} en ${sg.minutes} minuten.</p>
        <div class="row" style="gap:8px;margin-top:12px"><button class="btn sm" id="up">Naar niveau ${sg.level}</button><button class="btn sm glass" id="notyet">Nog niet</button></div>
      </section>` : ''}
      <div class="flow-bottom"><button class="btn big glass" id="home">Terug naar vandaag</button></div>`;
    $('#home').onclick = endFlow;
    if (sg) {
      $('#up').onclick = async () => { await api('api/niveau', { level: sg.level }); $('#sugg').innerHTML = `<div class="num" style="font-size:20px;text-transform:uppercase">Niveau ${sg.level} staat klaar</div><p class="small muted" style="margin:4px 0 0">Morgen begin je op het nieuwe niveau.</p>`; };
      $('#notyet').onclick = async () => { await api('api/niveau', { snooze: true }); $('#sugg').remove(); };
    }
    beep(988, 200); setTimeout(() => beep(1318, 300), 220);
  }

  route();
})();
