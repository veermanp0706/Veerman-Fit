/* Fit – frontend. Vanilla JS, geen build-stap. Alle URL's zijn relatief (werkt via ingress én poort 8100). */
(() => {
  'use strict';

  // ---------- hulpjes ----------
  const $ = (s, el = document) => el.querySelector(s);
  const view = $('#view');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const DAYS = ['ZO', 'MA', 'DI', 'WO', 'DO', 'VR', 'ZA'];
  const MONTHS = ['jan', 'feb', 'mrt', 'apr', 'mei', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec'];
  const ACCENT = '#C6F432', VIOLET = '#8E86FF';

  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const nl = (n, d = 1) => n == null ? '–' : Number(n).toLocaleString('nl-NL', { minimumFractionDigits: d, maximumFractionDigits: d });
  const signed = (n, d = 1) => n == null ? '' : (n > 0 ? '+' : n < 0 ? '−' : '±') + nl(Math.abs(n), d);
  const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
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
        out += `<path d="${smoothPath(P)}" fill="none" stroke="${l.color || sd.color}" stroke-width="${l.width || 3}" stroke-opacity="${l.opacity || 1}" stroke-linecap="round" stroke-linejoin="round"/>`;
      }
      return out;
    };
    if (R) svg += drawSide(spec.right, R);
    svg += drawSide(spec.left, L);
    // x-as: begin, midden en eind
    const span = (x1 - x0) / 864e5;
    const fmtX = (t) => { const dd = new Date(t); return span <= 70 ? `${dd.getDate()} ${MONTHS[dd.getMonth()]}` : `${MONTHS[dd.getMonth()]}${span > 400 ? " '" + String(dd.getFullYear()).slice(2) : ''}`; };
    const xs = [x0, (x0 + x1) / 2, x1];
    xs.forEach((t, i) => { svg += txt(X(t).toFixed(1), H - 5, fmtX(t), ['start', 'middle', 'end'][i], '#A3A9BC'); });
    return svg + '</svg>';
  }
  function legend(items) {
    return `<div class="legend">${items.map(([t, c, bar]) => `<span><i style="background:${c};height:${bar ? 8 : 3}px"></i>${esc(t)}</span>`).join('')}</div>`;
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
  const ROUTES = { vandaag: renderToday, training: renderTraining, voeding: renderVoeding, weekmenu: renderWeekmenu, maaltijden: renderMeals, boodschappen: renderShopping, 'per-maaltijd': renderPerMeal, inzicht: renderInsight, instellingen: renderSettings };
  const TAB_OF = { weekmenu: 'voeding', maaltijden: 'voeding', boodschappen: 'voeding', 'per-maaltijd': 'voeding' };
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
  async function renderToday() {
    const d = await api('api/vandaag');
    const date = parseDay(d.date);
    const p = d.plan;
    const list = p.exercises.map((ex, i) => `<div class="item"><span class="n">${String(i + 1).padStart(2, '0')}</span><span class="grow">${esc(ex.name)}</span><span class="val">${setsText(ex)}</span></div>`).join('');
    const w = d.weight, f = d.bodyfat;
    const health = w.last == null ? `
      <div class="card soft"><div class="eyebrow">Gewicht en vet</div>
        <p class="muted" style="margin:8px 0 12px">Nog geen metingen. Importeer je historie uit Apple Gezondheid.</p>
        <a class="btn glass sm" href="#instellingen">Naar instellingen</a></div>` : `
      <div class="card soft">
        <div class="between" style="align-items:flex-end">
          <div><div class="row small muted" style="gap:6px"><span style="width:10px;height:3px;border-radius:2px;background:${ACCENT}"></span>Gewicht</div>
            <div class="num" style="font-size:28px">${nl(w.last)} <span class="muted" style="font-size:15px">KG</span></div></div>
          <div class="eyebrow" style="font-size:12px;padding-bottom:6px">30 dagen</div>
          <div style="text-align:right"><div class="row small muted" style="gap:6px;justify-content:flex-end"><span style="width:10px;height:3px;border-radius:2px;background:${VIOLET}"></span>Vet</div>
            <div class="num" style="font-size:28px">${f.last == null ? '–' : nl(f.last)} <span class="muted" style="font-size:15px">%</span></div></div>
        </div>
        <div style="margin-top:8px">${axisChart({ h: 130, ticks: 4, label: 'Gewicht en vetpercentage, laatste 30 dagen',
          left: { unit: 'kg', color: ACCENT, lines: [{ pts: w.ma }] },
          right: f.ma.length ? { unit: 'vet %', color: VIOLET, lines: [{ pts: f.ma, width: 2.5 }] } : null })}</div>
        <div class="between small" style="margin-top:4px"><span class="accent">${signed(w.delta)} kg</span><span class="violet">${f.delta == null ? '' : signed(f.delta) + ' %'}</span></div>
      </div>`;

    view.innerHTML = `
      <header class="between" style="align-items:flex-start">
        <div><div class="eyebrow">${DAYS[date.getDay()]} ${date.getDate()} ${MONTHS[date.getMonth()].toUpperCase()} · DAG ${d.day_number}</div>
          <h1 class="h1">${greeting()}</h1></div>
        <a class="icon-btn" href="#instellingen" aria-label="Instellingen">${ICON.gear}</a>
      </header>
      <section class="card row" style="gap:18px;padding:16px 18px">
        ${ring(d.week.count, 7)}
        <div style="display:flex;flex-direction:column;gap:6px">
          <div class="num" style="font-size:40px;line-height:1">${d.streak} <span class="muted" style="font-size:18px;letter-spacing:.08em">${d.streak === 1 ? 'DAG' : 'DAGEN'}</span></div>
          <div class="muted" style="font-size:14px">op rij getraind</div>
          <div class="muted" style="font-size:14px">Langste reeks: <strong style="color:var(--ink)">${d.longest}</strong></div>
        </div>
      </section>
      <section class="card">
        <div class="between"><div class="eyebrow">${esc(p.day_name)}${cycleIndex(d.cycle, p.day) >= 0 ? ` · dag ${cycleIndex(d.cycle, p.day) + 1} van ${d.cycle.length}` : ''}</div>
          <span class="pill">${d.trained_today ? 'GEDAAN ✓' : `${p.minutes} MIN · NIV. ${p.level}`}</span></div>
        ${cycleIndex(d.cycle, p.day) >= 0 ? `<div class="cycle">${d.cycle.map((c) => `<span class="${c.type === p.day ? 'on' : ''}">${esc(c.name)}</span>`).join('')}</div>` : ''}
        ${d.trained_today ? '' : `<label class="quiet${d.quiet ? ' on' : ''}"><span class="violet">${ICON.moon}</span>
          <span class="grow"><span style="display:block;font-size:15px;font-weight:600">Stille training</span>
          <span class="small muted">Geen springoefeningen${d.quiet_before ? ` · automatisch vóór ${esc(d.quiet_before)}` : ''}</span></span>
          <span class="switch"><input type="checkbox" id="quiet"${d.quiet ? ' checked' : ''} aria-label="Stille training"><span></span></span></label>`}
        <div class="list" style="margin-top:10px">${list}</div>
        <button class="btn ${d.trained_today ? 'ghost' : ''}" id="start" style="margin-top:12px">${d.trained_today ? 'Nog een training' : 'Start training'}</button>
      </section>
      ${health}`;
    $('#start').onclick = startWorkout;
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

  // ---------- training-tab ----------
  async function renderTraining() {
    const d = await api('api/training');
    const levels = d.levels.map((l) => `
      <button class="item" data-level="${l.level}" style="all:unset;box-sizing:border-box;width:100%;display:flex;gap:12px;padding:10px 0;border-top:1px solid var(--line-2);cursor:pointer;align-items:center">
        <span class="num" style="font-size:24px;width:26px;color:${l.level === d.plan.level ? ACCENT : 'var(--muted)'}">${l.level}</span>
        <span style="flex:1"><span style="display:block">${esc(l.describe)}</span></span>
        ${l.level === d.plan.level ? '<span class="pill">HUIDIG</span>' : ''}
      </button>`).join('');
    const recent = d.recent.length ? d.recent.map((r) => {
      const dt = parseDay(r.day);
      return `<div class="item"><span class="grow">${DAYS[dt.getDay()].toLowerCase()} ${dt.getDate()} ${MONTHS[dt.getMonth()]}<span class="small muted" style="display:block">${esc(r.day_name || 'niveau ' + r.level)}</span></span>
        <span class="val">${r.reps} herh. · ${mmss(r.duration_s || 0)}</span><span style="width:20px;text-align:right" class="${r.met ? 'accent' : 'muted'}">${r.met ? '✓' : '·'}</span></div>`;
    }).join('') : '<p class="muted small">Nog geen trainingen.</p>';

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
      <header><div class="eyebrow">Niveau ${d.plan.level} · 3-daagse cyclus</div><h1 class="h1">Training</h1></header>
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
      <section class="card soft"><div class="eyebrow">Laatste trainingen</div><div class="list" style="margin-top:8px">${recent}</div></section>`;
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

  // ---------- voeding ----------
  const DOW_LONG = { ma: 'maandag', di: 'dinsdag', wo: 'woensdag', do: 'donderdag', vr: 'vrijdag', za: 'zaterdag', zo: 'zondag' };
  const shortDate = (iso) => { const t = parseDay(iso); return `${t.getDate()} ${MONTHS[t.getMonth()]}`; };
  const mealVals = (m) => [m.kcal != null ? nl(m.kcal, 0) + ' kcal' : '', m.protein != null ? nl(m.protein, 0) + ' g eiwit' : ''].filter(Boolean).join(' · ') || 'geen voedingswaarden';
  function ago(iso) {
    if (!iso) return 'nog niet gegeten';
    const days = Math.round((parseDay(isoDay(new Date())) - parseDay(iso)) / 864e5);
    return days <= 0 ? 'vandaag' : days === 1 ? 'gisteren' : days < 21 ? `${days} dagen geleden` : `${Math.round(days / 7)} weken geleden`;
  }
  let foodMeals = [], weekStart = null;

  function dayRow(d, action) {
    const label = `<div class="day-lbl"><div class="eyebrow" style="font-size:12px;${d.today ? 'color:var(--accent)' : ''}">${d.dow.toUpperCase()}</div><div class="num" style="font-size:22px;line-height:1">${parseDay(d.day).getDate()}</div></div>`;
    const mid = d.meal
      ? `<div class="grow" style="min-width:0"><div class="ellipsis" style="font-size:16px">${esc(d.meal.name)}</div><div class="small muted">${d.meal.kcal != null ? nl(d.meal.kcal, 0) + ' kcal' : 'geen voedingswaarden'}${d.today ? ' · vandaag' : ''}</div></div>`
      : '<div class="grow muted" style="font-size:15px">Nog niets gekozen</div>';
    return `${label}${mid}${action}`;
  }

  async function renderVoeding() {
    const d = await api('api/voeding');
    foodMeals = d.meals;
    weekStart = d.week.start;
    const n = d.nutrition, t = d.tonight;
    const tonight = t ? `
      <section class="card">
        <div class="between"><h2 class="eyebrow" style="margin:0">Vanavond</h2>${t.kcal != null ? `<span class="pill">${mealVals(t)}</span>` : ''}</div>
        <div class="h1" style="font-size:32px;margin-top:8px">${esc(t.name)}</div>
        ${t.tip ? `<div class="tip">${ICON.bulb}<div><strong>Tip voor je bord:</strong> ${esc(t.tip)}</div></div>` : ''}
      </section>` : `
      <section class="card soft"><h2 class="eyebrow" style="margin:0">Vanavond</h2>
        <p class="muted" style="margin:8px 0 12px">Nog niets gekozen voor vandaag.</p>
        <a class="btn sm glass" href="#weekmenu">Naar het weekmenu</a></section>`;
    const days = d.week.days.map((x) => `<a href="#weekmenu" class="day-row${x.today ? ' today' : ''}">${dayRow(x, `<span class="muted">${ICON.chev}</span>`)}</a>`).join('');
    const stat = (v, unit, lbl) => `<div><div class="num" style="font-size:24px;white-space:nowrap">${nl(v, 0)}<span class="muted" style="font-size:13px"> ${unit}</span></div><div class="small muted">${lbl}</div></div>`;
    let lifesum;
    if (d.has_items) {
      lifesum = todayEatenCard(d.today);
    } else if (n.avg) {
      const max = Math.max(...n.daily.map((x) => x.energy), 1);
      const bars = n.daily.map((x, i) => `<div class="bar-col"><div style="height:${Math.round(x.energy / max * 70)}px;background:${i === n.daily.length - 1 ? ACCENT : 'rgba(255,255,255,0.2)'}"></div><span>${'zmdwdvz'[parseDay(x.day).getDay()].toUpperCase()}</span></div>`).join('');
      lifesum = `
        <div class="between" style="align-items:baseline"><h2 class="eyebrow" style="margin:0">Uit Lifesum</h2>
          <span class="small muted">gem. ${n.days} ${n.days === 1 ? 'dag' : 'dagen'} t/m ${shortDate(n.last_day)}</span></div>
        <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:10px">
          ${stat(n.avg.energy, 'kcal', 'energie')}${stat(n.avg.protein, 'g', 'eiwit')}${stat(n.avg.carbs, 'g', 'koolhydraten')}${stat(n.avg.fat, 'g', 'vet')}</div>
        <div class="bars" role="img" aria-label="Energie per dag, de laatste ${n.days} dagen">${bars}</div>
        <p class="small muted" style="margin:12px 0 0">Bijgewerkt bij elke import van je Gezondheid-export.</p>`;
    } else {
      lifesum = `<h2 class="eyebrow" style="margin:0">Uit Lifesum</h2>
        <p class="small muted" style="margin:8px 0 0">Nog geen voedingswaarden. Importeer je Gezondheid-export in Instellingen; wat Lifesum naar Gezondheid schrijft, komt dan hier.</p>`;
    }
    const top = foodMeals.slice(0, 3).map((m) => mealLink(m)).join('');
    view.innerHTML = `
      <header><div class="eyebrow">${['ZO', 'MA', 'DI', 'WO', 'DO', 'VR', 'ZA'][new Date().getDay()]} ${shortDate(isoDay(new Date())).toUpperCase()}</div><h1 class="h1">Voeding</h1></header>
      ${tonight}
      <section class="card">
        <div class="between"><h2 class="eyebrow" style="margin:0">Weekmenu</h2><a class="link accent" href="#weekmenu" style="padding-right:0">Bewerken ${ICON.chev}</a></div>
        <div style="margin-top:2px">${days}</div>
        <a class="btn sm glass" href="#boodschappen" style="margin-top:14px">${ICON.list} Boodschappen</a>
      </section>
      <section class="card soft">${lifesum}</section>
      <section class="card">
        <div class="between"><h2 class="eyebrow" style="margin:0">Avondmaaltijden</h2><span class="small muted">${foodMeals.length}</span></div>
        ${foodMeals.length ? `<div style="margin-top:4px">${top}</div>
          <a class="link accent" href="#maaltijden" style="padding-left:0">Alle ${foodMeals.length} maaltijden ${ICON.chev}</a>`
        : `<p class="small muted" style="margin:8px 0 12px">Nog geen maaltijden. Voeg jullie vaste avondmaaltijden toe.</p>
          <button class="btn sm glass" id="meal-add">${ICON.plus} Maaltijd toevoegen</button>`}
      </section>`;
    bindMealLinks(renderVoeding);
    const add = $('#meal-add');
    if (add) add.onclick = () => editMeal({}, renderVoeding);
  }

  function mealLink(m) {
    return `<button class="meal-row" data-meal="${m.id}"><span style="min-width:0"><span class="ellipsis" style="display:block;font-size:16px">${esc(m.name)}</span><span class="small muted">${mealVals(m)}</span></span><span class="muted">${ICON.chev}</span></button>`;
  }
  function bindMealLinks(after) {
    view.querySelectorAll('[data-meal]').forEach((b) => {
      b.onclick = () => editMeal(foodMeals.find((m) => String(m.id) === b.dataset.meal), after);
    });
  }

  async function renderWeekmenu() {
    const d = await api('api/voeding' + (weekStart ? '?week=' + weekStart : ''));
    foodMeals = d.meals;
    const wk = d.week;
    weekStart = wk.start;
    const rows = wk.days.map((x, i) => `<div class="day-row${x.today ? ' today' : ''}">${dayRow(x,
      `<button class="icon-btn" data-day="${i}" aria-label="${x.meal ? 'Andere maaltijd' : 'Maaltijd kiezen'} voor ${DOW_LONG[x.dow]} ${shortDate(x.day)}">${x.meal ? ICON.fill : ICON.plus}</button>`)}</div>`).join('');
    const empty = wk.days.some((x) => !x.meal);
    view.innerHTML = `
      <header class="row"><a class="icon-btn" href="#voeding" aria-label="Terug naar Voeding">${ICON.back}</a>
        <div><div class="eyebrow">Week ${wk.weeknr}</div><h1 class="h1" style="font-size:36px;margin-top:2px">Weekmenu</h1></div></header>
      <div class="card soft between" style="padding:6px">
        <button class="icon-btn plain" id="wk-prev" aria-label="Vorige week">${ICON.back}</button>
        <div class="num" style="font-size:17px;letter-spacing:.08em">${shortDate(wk.start).toUpperCase()} – ${shortDate(wk.end).toUpperCase()}</div>
        <button class="icon-btn plain" id="wk-next" aria-label="Volgende week">${ICON.chev}</button>
      </div>
      <section class="card" style="padding:8px 10px">${rows}</section>
      <div class="between small muted" style="font-size:14px;padding:0 4px"><span>Gem. avondeten</span>
        <span style="color:var(--ink)">${wk.avg_kcal != null ? `<strong style="font-weight:600">${nl(wk.avg_kcal, 0)} kcal</strong> · ` : ''}${wk.with_kcal} van ${wk.chosen} met waarden</span></div>
      ${empty ? `<button class="btn" id="wk-fill">${ICON.fill} Lege dagen invullen</button>
        <p class="small muted" style="margin:-4px 4px 0;text-align:center">Kiest maaltijden die je de afgelopen twee weken niet at.</p>` : ''}
      <p class="small" id="wk-err" role="alert" style="color:#ff8a8a;margin:0"></p>`;
    const shift = (n) => { const t = parseDay(wk.start); t.setDate(t.getDate() + n); weekStart = isoDay(t); renderWeekmenu(); };
    $('#wk-prev').onclick = () => shift(-7);
    $('#wk-next').onclick = () => shift(7);
    view.querySelectorAll('[data-day]').forEach((b) => { b.onclick = () => chooseMeal(wk.days[+b.dataset.day]); });
    const fill = $('#wk-fill');
    if (fill) fill.onclick = async () => {
      fill.disabled = true;
      try { await api('api/menu/invullen', { week: wk.start }); renderWeekmenu(); }
      catch (e) { $('#wk-err').textContent = e.message; fill.disabled = false; }
    };
  }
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

  async function chooseMeal(day) {
    const d = await api('api/voeding?week=' + weekStart);
    foodMeals = d.meals;
    const inWeek = {};
    d.week.days.forEach((x) => { if (x.meal && x.day !== day.day) inWeek[x.meal.id] = x; });
    let picked = day.meal ? day.meal.id : null;
    const sheet = openSheet(`
      <div class="between" style="align-items:flex-start">
        <div><div class="eyebrow">${DOW_LONG[day.dow]} ${shortDate(day.day)}</div><h2 id="sheet-title" class="h1" style="font-size:32px">Kies een maaltijd</h2></div>
        <button class="icon-btn" data-close aria-label="Sluiten">${ICON.close}</button></div>
      <label class="in"><span class="sr">Zoek een maaltijd</span><input type="search" id="pick-q" placeholder="Zoeken" autocomplete="off"></label>
      <div id="pick-list" style="display:flex;flex-direction:column;gap:2px;margin-top:10px"></div>
      <button class="btn sm glass" id="pick-new" style="margin-top:12px">${ICON.plus} Nieuwe maaltijd</button>
      <button class="btn" id="pick-ok" style="margin-top:10px"></button>
      ${day.meal ? '<button class="link" id="pick-clear" style="width:100%;justify-content:center;font-size:15px">Dag leeg laten</button>' : ''}`);
    const list = $('#pick-list', sheet), ok = $('#pick-ok', sheet);
    function draw() {
      const q = $('#pick-q', sheet).value.trim().toLowerCase();
      list.innerHTML = foodMeals.filter((m) => m.name.toLowerCase().includes(q)).map((m) => {
        const w = inWeek[m.id];
        const tag = w ? `<span class="pill grey">al op ${w.dow} ${parseDay(w.day).getDate()}</span>` : `<span class="small muted" style="white-space:nowrap">${ago(m.last)}</span>`;
        return `<button class="pick${m.id === picked ? ' on' : ''}${w ? ' dim' : ''}" data-id="${m.id}" aria-pressed="${m.id === picked}"><span style="min-width:0"><span class="ellipsis" style="display:block;font-size:16px">${esc(m.name)}</span><span class="small muted">${mealVals(m)}</span></span>${tag}</button>`;
      }).join('') || '<p class="small muted" style="margin:8px 4px">Geen maaltijd gevonden.</p>';
      list.querySelectorAll('[data-id]').forEach((b) => { b.onclick = () => { picked = +b.dataset.id; draw(); }; });
      const m = foodMeals.find((x) => x.id === picked);
      ok.textContent = m ? `Kies ${m.name}` : 'Kies een maaltijd';
      ok.disabled = !m;
    }
    $('#pick-q', sheet).oninput = draw;
    draw();
    ok.onclick = async () => { await api('api/menu', { day: day.day, meal_id: picked }); closeSheet(); renderWeekmenu(); };
    const clear = $('#pick-clear', sheet);
    if (clear) clear.onclick = async () => { await api('api/menu', { day: day.day, meal_id: null }); closeSheet(); renderWeekmenu(); };
    $('#pick-new', sheet).onclick = () => editMeal({}, async (saved) => {
      if (saved) await api('api/menu', { day: day.day, meal_id: saved });
      renderWeekmenu();
    });
  }

  async function renderMeals() {
    const d = await api('api/voeding');
    foodMeals = d.meals;
    view.innerHTML = `
      <header class="row"><a class="icon-btn" href="#voeding" aria-label="Terug naar Voeding">${ICON.back}</a>
        <h1 class="h1" style="font-size:36px;margin:0">Maaltijden</h1></header>
      <label class="in" style="margin:0"><span class="sr">Zoek een maaltijd</span><input type="search" id="meal-q" placeholder="Zoeken" autocomplete="off"></label>
      <section class="card" style="padding:4px 18px" id="meal-list"></section>
      <button class="btn" id="meal-add">${ICON.plus} Maaltijd toevoegen</button>`;
    const draw = () => {
      const q = $('#meal-q').value.trim().toLowerCase();
      const ms = foodMeals.filter((m) => m.name.toLowerCase().includes(q));
      $('#meal-list').innerHTML = ms.map(mealLink).join('') || `<p class="small muted" style="margin:14px 0">${foodMeals.length ? 'Geen maaltijd gevonden.' : 'Nog geen maaltijden.'}</p>`;
      bindMealLinks(renderMeals);
    };
    $('#meal-q').oninput = draw;
    draw();
    $('#meal-add').onclick = () => editMeal({}, renderMeals);
  }

  function editMeal(m, after) {
    const sheet = openSheet(`
        <div class="between" style="align-items:flex-start">
          <h2 id="sheet-title" class="h1" style="font-size:32px;margin:0">${m.id ? 'Maaltijd' : 'Nieuwe maaltijd'}</h2>
          <button type="button" class="icon-btn" data-close aria-label="Sluiten">${ICON.close}</button>
        </div>
        <label class="in"><span>Naam</span><input name="name" required maxlength="80" value="${esc(m.name || '')}" placeholder="Bijv. Nasi met kip"></label>
        <label class="in"><span>Ingrediënten <em class="muted">(één per regel)</em></span><textarea name="ingredients" rows="5" placeholder="Rijst&#10;Kipdijfilet&#10;Wokgroente">${esc(m.ingredients || '')}</textarea></label>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
          <label class="in"><span>Mijn portie (kcal)</span><input name="kcal" inputmode="numeric" value="${m.kcal ?? ''}" placeholder="650"></label>
          <label class="in"><span>Eiwit (g)</span><input name="protein" inputmode="numeric" value="${m.protein ?? ''}" placeholder="40"></label>
        </div>
        <label class="in"><span>Tip voor mijn bord</span><textarea name="tip" rows="2" placeholder="Bijv. halve portie rijst, dubbel groente">${esc(m.tip || '')}</textarea></label>
        ${m.id ? `<p class="small muted" style="margin:12px 0 0">Laatst gegeten: ${ago(m.last)}${m.times ? ` · ${m.times}× in ${new Date().getFullYear()}` : ''}</p>` : ''}
        <p class="small" id="meal-err" style="color:#ff8a8a;margin:8px 0 0" role="alert"></p>
        <button class="btn" type="submit" style="margin-top:10px">Opslaan</button>
        ${m.id ? '<button class="link" type="button" id="meal-del" style="width:100%;justify-content:center;font-size:15px;color:#ff8a8a">Verwijderen</button>' : ''}`, 'form');
    const form = $('#sheet-card', sheet);
    form.onsubmit = async (ev) => {
      ev.preventDefault();
      const body = Object.fromEntries(new FormData(form));
      if (m.id) body.id = m.id;
      try { const r = await api('api/maaltijd', body); closeSheet(); after(r.id); }
      catch (e) { $('#meal-err').textContent = e.message; }
    };
    const del = $('#meal-del', sheet);
    if (del) del.onclick = async () => {
      if (del.dataset.sure) { await api('api/maaltijd/verwijder', { id: m.id }); closeSheet(); after(null); }
      else { del.dataset.sure = '1'; del.textContent = 'Zeker weten? Tik nogmaals'; }
    };
    if (!m.id) form.elements.name.focus();
  }

  async function renderShopping() {
    const d = await api('api/boodschappen' + (weekStart ? '?week=' + weekStart : ''));
    const groups = d.groups.map((g) => `
      <section class="card" style="padding:14px 18px 6px"><h2 class="eyebrow" style="margin:0 0 4px">${esc(g.name)}</h2>
        ${g.items.map((it) => `<label class="shop${it.have ? ' have' : ''}"><input type="checkbox" data-item="${esc(it.key)}"${it.have ? ' checked' : ''}><span class="box" aria-hidden="true">${ICON.check}</span>
          <span class="grow"><span class="nm">${esc(it.name)}</span>${it.count > 1 ? `<span class="small muted" style="display:block;font-size:12px">${esc(it.meals.join(', ').toLowerCase())}</span>` : ''}</span>
          <span class="muted" style="font-size:14px">${it.count}×</span></label>`).join('')}
      </section>`).join('');
    view.innerHTML = `
      <header class="row"><a class="icon-btn" href="#voeding" aria-label="Terug naar Voeding">${ICON.back}</a>
        <div><div class="eyebrow">${shortDate(d.start).toUpperCase()} – ${shortDate(d.end).toUpperCase()} · ${d.meals} ${d.meals === 1 ? 'maaltijd' : 'maaltijden'}</div><h1 class="h1" style="font-size:32px;margin-top:2px">Boodschappen</h1></div></header>
      <p class="small muted" style="margin:0;font-size:14px;line-height:1.45">Alle ingrediënten van het weekmenu, dubbele samengevoegd. Vink af wat je al in huis hebt; de rest schrijf je op je briefje.</p>
      ${groups || `<section class="card soft"><p class="muted" style="margin:0 0 12px">${d.meals ? 'De maaltijden van deze week hebben nog geen ingrediënten.' : 'Er staat nog niets in het weekmenu van deze week.'}</p><a class="btn sm glass" href="#weekmenu">Naar het weekmenu</a></section>`}
      ${d.without.length ? `<p class="small muted" style="margin:0 4px;text-align:center">${esc(d.without.join(', '))} ${d.without.length === 1 ? 'staat' : 'staan'} zonder ingrediënten in het menu.</p>` : ''}`;
    view.querySelectorAll('[data-item]').forEach((cb) => {
      cb.onchange = () => {
        cb.closest('.shop').classList.toggle('have', cb.checked);
        api('api/boodschappen/vink', { week: d.start, item: cb.dataset.item, have: cb.checked });
      };
    });
  }

  // ---------- voeding per maaltijd ----------
  const MEAL_COLOR = { ontbijt: '#FFB870', lunch: '#5CC8F2', diner: ACCENT, snack: VIOLET };
  const MEAL_ORDER = ['ontbijt', 'lunch', 'diner', 'snack'];
  const MEAL_NAME = { ontbijt: 'Ontbijt', lunch: 'Lunch', diner: 'Diner', snack: 'Snacks' };
  const MACRO = [['protein', 'Eiwit', 'rgba(242,244,250,0.9)'], ['carbs', 'Koolh.', 'rgba(242,244,250,0.55)'], ['fat', 'Vet', 'rgba(242,244,250,0.28)']];
  const kc = (v) => nl(v, 0);
  function stackBar(parts, h = 12) {
    const tot = parts.reduce((a, p) => a + p[0], 0);
    if (!tot) return `<div style="height:${h}px;border-radius:${h / 2}px;background:rgba(255,255,255,0.08)"></div>`;
    return `<div class="stack" style="height:${h}px;border-radius:${h / 2}px">${parts.filter((p) => p[0] > 0).map((p) => `<div style="flex:${p[0]};background:${p[1]}"></div>`).join('')}</div>`;
  }
  const dots = (items) => `<div class="dots">${items.map(([t, c, extra]) => `<span><i style="background:${c}"></i>${esc(t)}${extra ? ' ' + extra : ''}</span>`).join('')}</div>`;
  function macroBlock(m) {
    if (!m) return '';
    return `${stackBar(MACRO.map(([k, , c]) => [m[k].pct, c]), 10)}
      <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:10px">${MACRO.map(([k, n, c]) => `
        <div><div class="num" style="font-size:22px">${m[k].g} <span class="muted" style="font-size:13px">g</span></div>
          <div class="small muted"><i class="sw" style="background:${c}"></i>${n} · ${m[k].pct}%</div></div>`).join('')}</div>`;
  }
  function todayEatenCard(t) {
    const parts = t.meals.map((m) => [m.energy, MEAL_COLOR[m.meal]]);
    const left = t.goal ? t.goal - t.energy : null;
    if (left > 0) parts.push([left, 'rgba(255,255,255,0.08)']);
    return `
      <div class="between" style="align-items:baseline"><h2 class="eyebrow" style="margin:0">Vandaag gegeten</h2><span class="small muted">uit Lifesum</span></div>
      <div class="between" style="align-items:baseline;margin-top:4px"><div class="num" style="font-size:34px">${kc(t.energy)} <span class="muted" style="font-size:15px">KCAL</span></div>
        <span class="small muted" style="font-size:14px">${t.goal ? (left > 0 ? `nog ±${kc(left)} tot je doel` : `${kc(-left)} boven je doel`) : ''}</span></div>
      <div style="margin-top:10px">${stackBar(parts)}</div>
      ${dots(t.meals.map((m) => [m.name, MEAL_COLOR[m.meal], m.energy ? kc(m.energy) : '–']))}
      <div class="small muted" style="margin-top:10px">${t.macros.protein.g} g eiwit · ${t.macros.carbs.g} g koolh. · ${t.macros.fat.g} g vet</div>
      <a class="link accent" href="#per-maaltijd" style="padding-left:0">Per maaltijd, dag, week en maand ${ICON.chev}</a>`;
  }

  let pmKind = 'dag', pmDate = null;
  function pmShift(dir) {
    const t = parseDay(pmDate);
    if (pmKind === 'dag') t.setDate(t.getDate() + dir);
    else if (pmKind === 'week') t.setDate(t.getDate() + 7 * dir);
    else { t.setDate(1); t.setMonth(t.getMonth() + dir); }
    pmDate = isoDay(t);
    renderPerMeal();
  }
  const MONTHS_LONG = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober', 'november', 'december'];
  const DAYS_SHORT = ['zo', 'ma', 'di', 'wo', 'do', 'vr', 'za'];
  function stackedChart(days, avg) {
    const W = 340, H = 210, pl = 40, pr = 8, pt = 22, pb = 24, iw = W - pl - pr, ih = H - pt - pb;
    const max = Math.max(1000, ...days.map((d) => d.meals.reduce((a, b) => a + b, 0)), avg || 0);
    const tk = ticksFor(0, max, 4, true), top = tk[tk.length - 1];
    const Y = (v) => pt + ih * (1 - v / top);
    let s = `<svg class="axis-chart" width="100%" viewBox="0 0 ${W} ${H}" role="img" aria-label="Energie per dag in kcal, opgebouwd uit ontbijt, lunch, diner en snacks">`;
    s += `<text x="${pl - 6}" y="11" text-anchor="end" font-family="Barlow Condensed, sans-serif" font-size="12" font-weight="700" letter-spacing="1" fill="#A3A9BC">KCAL</text>`;
    tk.forEach((v, i) => { const y = Y(v); s += `<line x1="${pl}" y1="${y.toFixed(1)}" x2="${W - pr}" y2="${y.toFixed(1)}" stroke="rgba(255,255,255,${i ? 0.07 : 0.14})"/><text x="${pl - 6}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-family="Barlow, sans-serif" font-size="11" fill="#A3A9BC">${fmtTick(v)}</text>`; });
    const n = days.length, slot = iw / n, bw = slot * (n > 10 ? 0.55 : 0.62);
    const every = n > 10 ? 5 : 1;
    days.forEach((d, i) => {
      const x = pl + slot * i + (slot - bw) / 2;
      let base = 0;
      d.meals.forEach((v, j) => {
        if (!v) return;
        const y0 = Y(base), y1 = Y(base + v);
        s += `<rect x="${x.toFixed(1)}" y="${y1.toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(0.5, y0 - y1 - 1.2).toFixed(1)}" rx="2" fill="${MEAL_COLOR[MEAL_ORDER[j]]}" opacity="${d.logged && !d.complete ? 0.35 : 1}"/>`;
        base += v;
      });
      const t = parseDay(d.day);
      const lbl = n > 10 ? (t.getDate() === 1 || t.getDate() % every === 0 ? String(t.getDate()) : '') : DAYS_SHORT[t.getDay()];
      if (lbl) s += `<text x="${(x + bw / 2).toFixed(1)}" y="${H - 6}" text-anchor="middle" font-family="Barlow, sans-serif" font-size="11" fill="#A3A9BC">${lbl}</text>`;
    });
    if (avg) { const y = Y(avg); s += `<line x1="${pl}" y1="${y.toFixed(1)}" x2="${W - pr}" y2="${y.toFixed(1)}" stroke="#F2F4FA" stroke-dasharray="4 4" stroke-opacity="0.6"/><text x="${W - pr}" y="${(y - 5).toFixed(1)}" text-anchor="end" font-family="Barlow, sans-serif" font-size="11" fill="#F2F4FA">gem. ${kc(avg)}</text>`; }
    return s + '</svg>';
  }
  function extrasBlock(x) {
    if (!x) return '';
    const it = [[x.fiber, 'g', 'vezels'], [x.sugar, 'g', 'suiker'], [x.satfat, 'g', 'verz. vet'], [nl(x.sodium / 1000, 1), 'g', 'natrium']];
    if (x.water) it.push([nl(x.water / 1000, 1), 'l', 'water']);
    return `<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px">${it.map(([v, u, n]) => `<div><div class="num" style="font-size:20px">${v} <span class="muted" style="font-size:12px">${u}</span></div><div class="small muted">${n}</div></div>`).join('')}</div>`;
  }
  function mealTable(rows) {
    return `<div class="mt-head"><span></span><span>Maaltijd</span><span>kcal/dag</span><span>deel</span><span>eiwit</span></div>
      ${rows.map((m) => `<div class="mt-row"><i style="background:${MEAL_COLOR[m.meal]}"></i><span>${esc(m.name)}</span><span class="num">${kc(m.energy)}</span><span class="muted">${m.share}%</span><span class="muted">${m.protein} g</span></div>`).join('')}`;
  }

  async function renderPerMeal() {
    const today = isoDay(new Date());
    if (!pmDate) pmDate = today;
    const d = await api(`api/voeding/periode?soort=${pmKind}&datum=${pmDate}`);
    const seg = `<div class="seg wide" role="group" aria-label="Periode">${['dag', 'week', 'maand'].map((k) => `<button data-k="${k}" class="${k === pmKind ? 'on' : ''}" aria-pressed="${k === pmKind}">${k}</button>`).join('')}</div>`;
    let label, sub, atEnd;
    if (pmKind === 'dag') {
      const t = parseDay(d.day);
      label = `${DAYS_SHORT[t.getDay()]} ${t.getDate()} ${MONTHS[t.getMonth()]}`;
      const diff = Math.round((parseDay(today) - t) / 864e5);
      sub = diff === 0 ? 'vandaag' : diff === 1 ? 'gisteren' : String(t.getFullYear());
      atEnd = d.day >= today;
    } else if (pmKind === 'week') {
      label = `week ${d.weeknr}`; sub = `${shortDate(d.start)} – ${shortDate(d.end)}`; atEnd = d.end >= today;
    } else {
      const t = parseDay(d.start);
      label = MONTHS_LONG[t.getMonth()]; sub = `${d.complete_days} van ${d.total_days} dagen volledig`; atEnd = d.end >= today;
    }
    const navRow = `<div class="between"><button class="icon-btn" id="pm-prev" aria-label="Vorige">${ICON.back}</button>
      <div style="text-align:center"><div class="num" style="font-size:20px;letter-spacing:.06em;text-transform:uppercase">${label}</div><div class="small muted">${sub}</div></div>
      <button class="icon-btn" id="pm-next" aria-label="Volgende"${atEnd ? ' disabled style="opacity:.3"' : ''}>${ICON.chev}</button></div>`;
    let body;
    if (pmKind === 'dag') {
      const empty = !d.items;
      body = empty ? `<section class="card soft"><p class="muted" style="margin:0">Op deze dag is niets gelogd in Lifesum (of nog niet geïmporteerd).</p></section>` : `
        <section class="card">
          <div class="between" style="align-items:baseline"><h2 class="eyebrow" style="margin:0">Totaal</h2>${d.goal ? `<span class="small muted">doel ${kc(d.goal)}</span>` : ''}</div>
          <div class="num" style="font-size:40px;margin-top:4px">${kc(d.energy)} <span class="muted" style="font-size:16px">KCAL</span></div>
          ${d.complete ? '' : `<p class="small" style="color:#FFB870;margin:4px 0 0">Onvolledig gelogd (onder 800 kcal): telt niet mee in gemiddelden.</p>`}
          <div style="margin-top:12px"><div class="small muted" style="margin-bottom:6px">Verdeling over de maaltijden</div>${stackBar(d.meals.map((m) => [m.energy, MEAL_COLOR[m.meal]]), 14)}
            ${dots(d.meals.map((m) => [m.name, MEAL_COLOR[m.meal], m.share + '%']))}</div>
          <div style="margin-top:16px"><div class="small muted" style="margin-bottom:6px">Voedingsstoffen (aandeel in kcal)</div>${macroBlock(d.macros)}</div>
        </section>
        <section class="card" style="padding:4px 18px">${d.meals.map((m) => `
          <button class="meal-line" data-meal="${m.meal}"${m.items ? '' : ' disabled'}>
            <i style="background:${MEAL_COLOR[m.meal]}"></i>
            <span class="grow" style="min-width:0"><span style="display:block;font-size:17px">${m.name}</span><span class="small muted">${m.items ? `${m.protein} g eiwit · ${m.carbs} g koolh. · ${m.fat} g vet · ${m.items} ${m.items === 1 ? 'product' : 'producten'}` : 'niets gelogd'}</span></span>
            <span style="text-align:right"><span class="num" style="display:block;font-size:22px">${kc(m.energy)}</span><span class="small muted" style="font-size:12px">kcal · ${m.share}%</span></span>
            <span class="muted">${m.items ? ICON.chev : ''}</span></button>`).join('')}</section>
        <section class="card soft"><h2 class="eyebrow" style="margin:0 0 4px">Meer voedingsstoffen</h2>
          <p class="small muted" style="margin:0 0 10px">Opgeteld uit je producten in Lifesum; water is het dagtotaal.</p>${extrasBlock(d.extras)}</section>`;
    } else {
      const inc = d.incomplete.length;
      body = !d.avg ? `<section class="card soft"><p class="muted" style="margin:0">Geen volledig gelogde dagen in deze ${pmKind}.</p></section>` : `
        <section class="card">
          <div class="between" style="align-items:baseline"><h2 class="eyebrow" style="margin:0">Gemiddeld per dag</h2>
            <span class="small muted">${pmKind === 'maand' ? 'vs. vorige maand' : `${d.complete_days} van ${d.total_days} dagen`}</span></div>
          <div class="between" style="align-items:baseline;margin-top:4px"><div class="num" style="font-size:40px">${kc(d.avg)} <span class="muted" style="font-size:16px">KCAL</span></div>
            ${pmKind === 'maand' && d.prev_avg ? `<span class="${d.avg <= d.prev_avg ? 'accent' : 'muted'}" style="font-size:14px">${signed(d.avg - d.prev_avg, 0)} kcal</span>` : ''}</div>
          <div style="margin-top:8px">${stackedChart(d.days, d.avg)}</div>
          ${dots(MEAL_ORDER.map((m) => [MEAL_NAME[m], MEAL_COLOR[m]]))}
          <p class="small muted" style="margin:8px 0 0">${inc ? `${inc} ${inc === 1 ? 'dag' : 'dagen'} onder 800 kcal (lichter getekend) ${inc === 1 ? 'telt' : 'tellen'} niet mee.` : 'Alleen volledig gelogde dagen tellen mee.'}</p>
        </section>
        <section class="card"><h2 class="eyebrow" style="margin:0 0 10px">Per maaltijd, gemiddeld</h2>${mealTable(d.meals)}</section>
        <section class="card soft"><h2 class="eyebrow" style="margin:0 0 8px">Voedingsstoffen per dag</h2>${macroBlock(d.macros)}
          <div style="margin-top:14px">${extrasBlock(d.extras)}</div></section>`;
    }
    view.innerHTML = `
      <header class="row"><a class="icon-btn" href="#voeding" aria-label="Terug naar Voeding">${ICON.back}</a>
        <div><div class="eyebrow">Uit Lifesum</div><h1 class="h1" style="font-size:32px;margin-top:2px">Per maaltijd</h1></div></header>
      ${seg}${navRow}${body}`;
    view.querySelectorAll('[data-k]').forEach((b) => { b.onclick = () => { pmKind = b.dataset.k; renderPerMeal(); }; });
    $('#pm-prev').onclick = () => pmShift(-1);
    $('#pm-next').onclick = () => { if (!atEnd) pmShift(1); };
    view.querySelectorAll('[data-meal]').forEach((b) => { b.onclick = () => mealSheet(d.day, b.dataset.meal); });
  }

  async function mealSheet(day, meal) {
    const sheet = openSheet('<p class="muted">Laden…</p>');
    const m = await api(`api/voeding/maaltijd?datum=${day}&maaltijd=${meal}`);
    const t = parseDay(day);
    $('#sheet-card', sheet).innerHTML = `
      <div class="between" style="align-items:flex-start">
        <div><div class="row" style="gap:8px"><i class="sw" style="background:${MEAL_COLOR[meal]};width:10px;height:10px"></i><span class="eyebrow">${DAYS[t.getDay()]} ${t.getDate()} ${MONTHS[t.getMonth()].toUpperCase()}</span></div>
          <h2 id="sheet-title" class="h1" style="font-size:32px;margin-top:6px">${esc(m.name)}</h2></div>
        <button class="icon-btn" data-close aria-label="Sluiten">${ICON.close}</button></div>
      <div class="between" style="align-items:baseline;margin-top:10px"><div class="num" style="font-size:34px">${kc(m.energy)} <span class="muted" style="font-size:15px">KCAL</span></div><span class="small muted">${m.share}% van de dag</span></div>
      <div style="margin-top:10px">${macroBlock(m.macros)}</div>
      <h3 class="eyebrow" style="margin:16px 0 2px">Producten</h3>
      ${m.items.map((p) => `<div class="prod"><span><span style="display:block;font-size:16px">${esc(p.name)}</span><span class="small muted">${p.amount ? esc(p.amount) + ' · ' : ''}E ${p.protein} · K ${p.carbs} · V ${p.fat} g</span></span>
        <span class="num" style="font-size:18px;white-space:nowrap">${kc(p.energy)} <span class="muted" style="font-size:12px">kcal</span></span></div>`).join('')}`;
    sheet.querySelectorAll('[data-close]').forEach((x) => { x.onclick = closeSheet; });
  }

  // ---------- inzicht ----------
  function energyCard(d, w) {
    const e = d.energy, last = e[e.length - 1][1], first = e[0][1];
    const since = e[0][0];
    const wpts = w.ma.filter((p) => p[0] >= since);
    return `
      <section class="card">
        <h2 class="eyebrow" style="margin:0">Eten en gewicht</h2>
        <div class="small muted" style="margin-top:4px">Gemiddelde energie per dag, per week</div>
        <div class="between" style="margin-top:12px;align-items:flex-start">
          <div><div class="row small muted" style="gap:6px"><span style="width:10px;height:3px;border-radius:2px;background:${ACCENT}"></span>Gewicht</div>
            <div class="num" style="font-size:28px">${nl(w.last)} <span class="muted" style="font-size:15px">KG</span></div></div>
          <div style="text-align:right"><div class="row small muted" style="gap:6px;justify-content:flex-end"><span style="width:10px;height:8px;border-radius:2px;background:${VIOLET}"></span>Energie</div>
            <div class="num" style="font-size:28px">${nl(last, 0)} <span class="muted" style="font-size:15px">KCAL/DAG</span></div>
            <div class="small violet">${signed(last - first, 0)} kcal sinds ${shortDate(since)}</div></div>
        </div>
        <div style="margin-top:10px">${axisChart({ h: 180, ticks: 4, label: 'Gewicht (kg, linker as) en gemiddelde energie per dag per week (kcal, rechter as)',
          left: { unit: 'kg', color: ACCENT, lines: wpts.length > 1 ? [{ pts: wpts }] : [] , zero: false },
          right: { unit: 'kcal', color: VIOLET, bars: e, zero: true } })}</div>
        ${legend([['Gewicht · linker as (kg)', ACCENT], ['Energie per dag · rechter as (kcal)', VIOLET, true]])}
        <div class="small muted" style="margin-top:6px;font-size:12px">Gemiddelde van volledig gelogde dagen${d.energy_low ? `; ${d.energy_low} ${d.energy_low === 1 ? 'dag' : 'dagen'} onder 800 kcal niet meegeteld` : ''}. De laatste staaf is de lopende week, t/m vandaag.</div>
      </section>`;
  }

  let insightPeriod = 'jaar', insightExercise = 'pushups';
  async function renderInsight() {
    const d = await api('api/inzicht?periode=' + insightPeriod);
    const w = d.weight, f = d.bodyfat;
    const label = { maand: 'deze maand', jaar: 'dit jaar', alles: 'in totaal' }[d.period];
    const cells = d.consistency.cells.map((c) => `<div style="border-radius:5px;background:${c === null ? 'transparent' : c ? ACCENT : 'rgba(255,255,255,0.08)'}"></div>`).join('');
    const ex = d.exercises;
    if (!ex.series[insightExercise]) insightExercise = Object.keys(ex.series)[0] || '';
    const sr = ex.series[insightExercise] || Array(ex.weeks).fill(null);
    const mon = new Date(); mon.setHours(12, 0, 0, 0); mon.setDate(mon.getDate() - ((mon.getDay() + 6) % 7));
    const wk = (i) => { const t = new Date(mon); t.setDate(t.getDate() - 7 * (sr.length - 1 - i)); return isoDay(t); };
    const exUnit = ex.kinds[insightExercise] === 'time' ? 'sec' : 'herh.';
    const exBars = sr.map((v, i) => [wk(i), v]).filter((p) => p[1] != null);
    view.innerHTML = `
      <header class="between" style="align-items:flex-end;flex-wrap:wrap"><h1 class="h1">Inzicht</h1>
        <div class="seg" role="group" aria-label="Periode">${['maand', 'jaar', 'alles'].map((p) => `<button data-p="${p}" class="${p === d.period ? 'on' : ''}" aria-pressed="${p === d.period}">${p}</button>`).join('')}</div></header>
      <section class="card">
        ${w.last == null ? '<p class="muted" style="margin:0">Nog geen gewichtsmetingen. Importeer je historie in Instellingen.</p>' : `
        <div class="between" style="align-items:flex-start">
          <div><div class="row small muted" style="gap:6px"><span style="width:10px;height:3px;border-radius:2px;background:${ACCENT}"></span>Gewicht</div>
            <div class="num" style="font-size:32px">${nl(w.last)} <span class="muted" style="font-size:16px">KG</span></div>
            <div class="small accent">${signed(w.delta)} kg ${label}</div></div>
          <div style="text-align:right"><div class="row small muted" style="gap:6px;justify-content:flex-end"><span style="width:10px;height:3px;border-radius:2px;background:${VIOLET}"></span>Vet</div>
            <div class="num" style="font-size:32px">${f.last == null ? '–' : nl(f.last)} <span class="muted" style="font-size:16px">%</span></div>
            <div class="small violet">${f.delta == null ? '' : signed(f.delta) + ' % ' + label}</div></div>
        </div>
        <div style="margin-top:12px">${axisChart({ h: 200, label: 'Gewicht (kg, linker as) en vetpercentage (%, rechter as)',
          left: { unit: 'kg', color: ACCENT, lines: [{ pts: w.points, width: 1.5, opacity: 0.3 }, { pts: w.ma, scaleFrom: w.points }] },
          right: f.ma.length ? { unit: 'vet %', color: VIOLET, lines: [{ pts: f.ma, width: 2.5 }] } : null })}</div>
        ${legend([['Gewicht · linker as (kg)', ACCENT], ...(f.ma.length ? [['Vetpercentage · rechter as (%)', VIOLET]] : [])])}
        <div class="small muted" style="margin-top:6px;font-size:12px">Dikke lijnen: gemiddelde over ${d.window || 7} dagen; dunne lijn: losse metingen</div>`}
      </section>
      ${d.energy && d.energy.length > 1 ? energyCard(d, w) : ''}
      <section class="card soft">
        <div class="between"><div class="eyebrow">12 weken</div><div class="num" style="font-size:22px;white-space:nowrap">${nl(d.consistency.per_week)} <span class="muted" style="font-size:13px">DAGEN/WEEK</span></div></div>
        <div style="display:grid;grid-template-columns:repeat(12,minmax(0,1fr));grid-auto-flow:column;grid-template-rows:repeat(7,18px);gap:4px;margin-top:12px" role="img" aria-label="Trainingsdagen in de laatste 12 weken">${cells}</div>
      </section>
      <section class="card soft">
        <div class="eyebrow">Per oefening</div>
        <div class="chips" style="margin-top:10px">${Object.keys(ex.names).map((k) => `<button class="chip ${k === insightExercise ? 'on' : ''}" data-ex="${k}">${esc(ex.names[k])}</button>`).join('')}</div>
        <div style="margin-top:12px">${exBars.length ? axisChart({ h: 160, ticks: 4, slots: sr.length, from: wk(0), to: wk(sr.length - 1),
          label: `Beste set per week in ${exUnit === 'sec' ? 'seconden' : 'herhalingen'}`,
          left: { unit: exUnit, color: ACCENT, bars: exBars, zero: true, labels: true } }) : '<p class="small muted">Nog geen gegevens.</p>'}</div>
        <div class="small muted" style="margin-top:6px;font-size:12px">Beste set per week (${ex.kinds[insightExercise] === 'time' ? 'seconden' : 'herhalingen'}) · laatste 8 weken, weken beginnen op maandag</div>
      </section>`;
    view.querySelectorAll('[data-p]').forEach((b) => { b.onclick = () => { insightPeriod = b.dataset.p; renderInsight(); }; });
    view.querySelectorAll('[data-ex]').forEach((b) => { b.onclick = () => { insightExercise = b.dataset.ex; renderInsight(); }; });
  }

  // ---------- instellingen ----------
  let importPoll;
  async function renderSettings() {
    const d = await api('api/instellingen');
    const r = d.reminder;
    const devOptions = d.devices.length
      ? d.devices.map((x) => `<option value="${esc(x)}" ${x === r.device ? 'selected' : ''}>${esc(x.replace('mobile_app_', '').replace(/_/g, ' '))}</option>`).join('')
      : '<option value="">Geen apparaten gevonden</option>';
    const ss = d.sensor_status, li = d.last_import;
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

      <div class="eyebrow" style="margin-top:10px">Voeding</div>
      <section class="card" style="padding:4px 18px">
        <div class="field"><div><label for="kgoal" class="label">Dagdoel energie</label><div class="small muted">Gebruikt op Vandaag gegeten en per dag</div></div>
          <span class="row" style="gap:6px"><input id="kgoal" class="input" inputmode="numeric" value="${d.kcal_goal ?? ''}" placeholder="2100" style="width:90px;text-align:right"><span class="small muted">kcal</span></span></div>
        <p class="small muted" style="margin:0 0 12px;line-height:1.45">Ontbijt, lunch, diner en snacks komen rechtstreeks uit Lifesum, net als productnamen en hoeveelheden. Dagen onder 800 kcal tellen als onvolledig.</p>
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
          ${sensorField('weight', 'Gewicht', 'kg')}
          ${sensorField('bodyfat', 'Vetpercentage', '%')}
          <div class="row small muted" style="gap:8px;margin-top:10px"><span style="width:8px;height:8px;border-radius:50%;background:${ss ? ACCENT : 'var(--muted)'}"></span>${ss ? `Bijgewerkt ${fmtAt(ss.at)}${ss.new ? ' · ' + ss.new + ' nieuw' : ''}` : 'Nog niet bijgewerkt'}</div>
          <button class="chip" id="sens-sync" style="margin-top:10px">Nu bijwerken</button>
        </div>
        <div class="field" style="display:block;padding:14px 0">
          <div style="font-size:16px">Historie importeren</div>
          <div class="small muted" style="margin-top:2px" id="imp-info">${li ? `Laatste import ${fmtAt(li.at)} · ${li.new} nieuwe metingen${li.first_day ? ' sinds ' + parseDay(li.first_day).getFullYear() : ''}` : 'Gezondheid-app → profiel → Exporteer alle gezondheidsgegevens.'}</div>
          <div id="imp-progress" hidden style="margin-top:10px"><div class="progress"><div style="width:0%"></div></div><div class="small muted" id="imp-text" style="margin-top:6px"></div></div>
          <label class="btn glass sm" style="margin-top:10px;width:auto;display:inline-flex;padding:0 16px;text-transform:none;letter-spacing:0;font-family:var(--body);font-size:14px;font-weight:500">
            ${ICON.upload} Export uploaden (.zip)<input type="file" id="imp-file" accept=".zip,application/zip" hidden></label>
        </div>
        ${li && li.survey ? surveyView(li.survey) : ''}
      </section>

      <div class="eyebrow" style="margin-top:10px">Metingen</div>
      <section class="card" style="padding:14px 18px">
        <div class="between"><div class="small muted">Laatste 30 dagen. Verberg een foute meting; die telt dan niet meer mee.</div></div>
        <div class="seg" role="group" aria-label="Soort meting" style="margin-top:10px;width:max-content">
          <button data-mt="bodyfat" class="on">Vet</button><button data-mt="weight">Gewicht</button></div>
        <div id="meas" class="list" style="margin-top:8px"><p class="small muted">Laden…</p></div>
      </section>
      <p class="small muted" style="text-align:center;font-size:12px">Fit ${esc(d.version)}</p>`;

    const save = async (patch) => { try { await api('api/instellingen', patch); toast('Opgeslagen'); } catch (e) { toast(e.message); } };
    $('#lv-down').onclick = async () => { await save({ level: d.level - 1 }); renderSettings(); };
    $('#lv-up').onclick = async () => { await save({ level: d.level + 1 }); renderSettings(); };
    $('#rest').onchange = (e) => save({ rest_s: +e.target.value });
    $('#quietb').onchange = (e) => save({ quiet_before: e.target.value });
    $('#kgoal').onchange = (e) => save({ kcal_goal: e.target.value.replace(/\D/g, '') });
    const sc = $('#survey-copy');
    if (sc) sc.onclick = async () => {
      const text = JSON.stringify(d.last_import.survey, null, 1);
      try { await navigator.clipboard.writeText(text); toast('Rapport gekopieerd'); }
      catch { const ta = document.createElement('textarea'); ta.value = text; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); ta.remove(); toast('Rapport gekopieerd'); }
    };
    $('#rem-on').onchange = (e) => save({ reminder: { enabled: e.target.checked, device: $('#rem-dev').value } });
    $('#rem-time').onchange = (e) => save({ reminder: { time: e.target.value } });
    $('#rem-dev').onchange = (e) => save({ reminder: { device: e.target.value } });
    $('#test').onclick = async () => { try { await api('api/meldingen/test', { device: $('#rem-dev').value }); toast('Testmelding verstuurd'); } catch (e) { toast(e.message); } };
    ['weight', 'bodyfat'].forEach((k) => {
      $('#sens-' + k).onchange = async (e) => { await save({ sensors: { [k]: e.target.value } }); renderSettings(); };
    });
    $('#sens-sync').onclick = async () => {
      try { const r = await api('api/sensoren/bijwerken', {}); toast(r.new ? `${r.new} nieuwe metingen` : 'Alles is al bijgewerkt'); renderSettings(); } catch (e) { toast(e.message); }
    };
    $('#imp-file').onchange = (e) => e.target.files[0] && upload(e.target.files[0]);
    if (d.import && ['uploading', 'parsing'].includes(d.import.state)) pollImport();
    view.querySelectorAll('[data-mt]').forEach((btn) => {
      btn.onclick = () => {
        view.querySelectorAll('[data-mt]').forEach((x) => x.classList.toggle('on', x === btn));
        loadMeasurements(btn.dataset.mt);
      };
    });
    loadMeasurements('bodyfat');
  }

  async function loadMeasurements(type) {
    const box = $('#meas');
    if (!box) return;
    const unit = type === 'weight' ? ' kg' : ' %';
    let d;
    try { d = await api(`api/metingen?type=${type}&dagen=30`); } catch (e) { box.innerHTML = `<p class="small muted">${esc(e.message)}</p>`; return; }
    if (!d.metingen.length) { box.innerHTML = '<p class="small muted">Geen metingen in de laatste 30 dagen.</p>'; return; }
    const label = { ok: '', afwijkend: '<span class="pill" style="background:rgba(255,170,60,.15);color:#FFB347">AFWIJKEND</span>', verborgen: '<span class="pill grey">VERBORGEN</span>' };
    box.innerHTML = d.metingen.map((m, i) => `
      <div class="item" style="align-items:center${m.status !== 'ok' ? ';opacity:.75' : ''}">
        <span class="grow"><span class="num" style="font-size:20px${m.status === 'verborgen' ? ';text-decoration:line-through' : ''}">${nl(m.value)}${unit}</span>
          <span class="small muted" style="display:block">${esc(m.tijd)} · ${m.source === 'sensor' ? 'sensor' : 'import'}</span></span>
        ${label[m.status] || ''}
        <button class="chip" data-mi="${i}" data-to="${m.status === 'ok' ? 'verborgen' : 'ok'}" style="height:32px;padding:0 12px">${m.status === 'ok' ? 'Verberg' : m.status === 'afwijkend' ? 'Goedkeuren' : 'Herstel'}</button>
      </div>`).join('');
    box.querySelectorAll('[data-mi]').forEach((b) => {
      b.onclick = async () => {
        const m = d.metingen[+b.dataset.mi];
        try { await api('api/metingen/status', { type, ts: m.ts, value: m.value, status: b.dataset.to }); loadMeasurements(type); toast('Bijgewerkt'); }
        catch (e) { toast(e.message); }
      };
    });
  }

  function showProgress(frac, text) {
    const box = $('#imp-progress');
    if (!box) return;
    box.hidden = false;
    $('div > div', box).style.width = Math.round(frac * 100) + '%';
    $('#imp-text').textContent = text;
  }

  function upload(file) {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', 'api/import');
    xhr.setRequestHeader('Content-Type', 'application/zip');
    xhr.upload.onprogress = (e) => e.lengthComputable && showProgress(e.loaded / e.total * 0.5, `Uploaden… ${Math.round(e.loaded / 1048576)} van ${Math.round(e.total / 1048576)} MB`);
    xhr.onload = () => { if (xhr.status >= 400) { toast(JSON.parse(xhr.responseText || '{}').fout || 'Upload mislukt'); return; } pollImport(); };
    xhr.onerror = () => toast('Upload mislukt');
    showProgress(0, 'Uploaden…');
    xhr.send(file);
  }

  // Wat schrijven voedingsapps naar Gezondheid? (tijdelijk, om Voeding per maaltijd op te bouwen)
  const NUTR_NL = { EnergyConsumed: 'Energie', Protein: 'Eiwit', Carbohydrates: 'Koolhydraten', FatTotal: 'Vet', Fiber: 'Vezels', Sugar: 'Suiker',
    FatSaturated: 'Verzadigd vet', FatMonounsaturated: 'Enkelv. onverz. vet', FatPolyunsaturated: 'Meerv. onverz. vet', Sodium: 'Natrium', Potassium: 'Kalium',
    Cholesterol: 'Cholesterol', Water: 'Water', Calcium: 'Calcium', Iron: 'IJzer', Caffeine: 'Cafeïne' };
  function surveyView(sv) {
    const rows = Object.entries(sv.nutrients || {}).map(([t, bySrc]) => Object.entries(bySrc).map(([src, d]) =>
      `<div class="item"><span class="grow">${esc(NUTR_NL[t] || t)}<span class="small muted" style="display:block">${esc(src)} · ${esc(d.unit)} · ${esc((d.first || '').slice(0, 10))} t/m ${esc((d.last || '').slice(0, 10))}</span></span><span class="val">${d.n.toLocaleString('nl-NL')}</span></div>`).join('')).join('');
    const meta = Object.entries(sv.record_metadata || {});
    const fg = sv.food_groups || {};
    const times = Object.entries(sv.energy_times_90d || {});
    return `
      <div class="field" style="display:block;padding:14px 0">
        <div style="font-size:16px">Voeding in je export</div>
        <div class="small muted" style="margin-top:2px">Wat apps zoals Lifesum naar Gezondheid schrijven. Hiermee bepalen we wat Voeding per maaltijd kan tonen.</div>
        <div class="list" style="margin-top:8px">${rows || '<p class="small muted">Geen voedingsgegevens gevonden.</p>'}</div>
        <div class="small" style="margin-top:10px;line-height:1.5">
          <div><strong>Productnamen:</strong> ${fg.n ? `ja, ${fg.n.toLocaleString('nl-NL')} producten (${esc(Object.keys(fg.sources).join(', '))})${fg.meta && fg.meta.HKFoodType ? ', bijv. ' + esc(fg.meta.HKFoodType.samples.slice(0, 3).join(', ')) : ''}` : 'nee'}</div>
          <div><strong>Extra gegevens:</strong> ${meta.length ? meta.map(([k, m]) => `${esc(k)} (${m.n}×${m.samples.length ? ': ' + esc(m.samples.slice(0, 3).join(', ')) : ''})`).join('; ') : 'geen'}</div>
          ${times.map(([src, t]) => `<div><strong>Tijdstippen ${esc(src)}:</strong> gem. ${nl(t.avg_times_per_day)} per dag (laatste 90 dagen)</div>`).join('')}
        </div>
        <button class="chip" id="survey-copy" style="margin-top:10px">Kopieer rapport</button>
      </div>`;
  }

  function pollImport() {
    clearInterval(importPoll);
    importPoll = setInterval(async () => {
      let s;
      try { s = await api('api/import/status'); } catch { return; }
      if (!$('#imp-progress')) { clearInterval(importPoll); return; }
      if (s.state === 'parsing') {
        const n = Object.values(s.counts || {}).reduce((a, b) => a + b, 0);
        showProgress(0.5 + 0.5 * (s.read / s.total), `Inlezen… ${n.toLocaleString('nl-NL')} metingen gevonden`);
      } else if (s.state === 'done') {
        clearInterval(importPoll);
        showProgress(1, `Klaar: ${s.new.toLocaleString('nl-NL')} nieuwe metingen`);
        toast('Import klaar');
        setTimeout(renderSettings, 1500);
      } else if (s.state === 'error') {
        clearInterval(importPoll);
        showProgress(0, 'Fout: ' + s.error);
      }
    }, 1000);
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
    return `<header class="row">
      <button class="icon-btn" id="quit" aria-label="Training stoppen">${ICON.close}</button>
      <div style="flex:1"><div class="eyebrow" style="font-size:13px">Oefening ${Math.min(flow.i + 1, n)} van ${n} · <span id="elapsed">${mmss((Date.now() - flow.started) / 1000)}</span></div>
        <div class="segments" style="grid-template-columns:repeat(${n},minmax(0,1fr))">${seg}</div></div></header>`;
  }

  function bindTop() {
    $('#quit').onclick = () => { if (confirm('Training stoppen? Je sets tot nu toe blijven bewaard.')) endFlow(); };
  }

  function updateElapsed() { const el = $('#elapsed'); if (el) el.textContent = mmss((Date.now() - flow.started) / 1000); }

  function renderWork() {
    stopTimers();
    const ex = flow.plan.exercises[flow.i];
    const doneHere = flow.done[ex.key] || [];
    const media = ex.video
      ? `<video src="${esc(ex.video)}" autoplay muted loop playsinline aria-label="Video: ${esc(ex.name)}"></video>`
      : Figures.render(ex.key, { still: reduced, label: 'Animatie: ' + ex.name });
    const isTime = ex.kind === 'time';
    let value = isTime ? 0 : (ex.previous && ex.previous[flow.s - 1]) || ex.target;
    value = Math.max(value, isTime ? 0 : ex.target);
    let running = false, t0 = 0;

    const chips = [
      ...doneHere.map((v, k) => `<span class="pill" style="text-transform:none;letter-spacing:0;font-family:var(--body);font-weight:500;font-size:14px;padding:6px 12px">Set ${k + 1}: ${v}${isTime ? ' s' : ''} ✓</span>`),
      ex.previous ? `<span class="pill grey" style="text-transform:none;letter-spacing:0;font-family:var(--body);font-weight:500;font-size:14px;padding:6px 12px">Vorige keer: ${ex.previous.join(' · ')}${isTime ? ' s' : ''}</span>` : '',
    ].join('');

    view.innerHTML = `${topBar()}
      <div style="margin-top:6px">
        <div class="eyebrow accent" style="font-size:16px">Set ${flow.s} van ${ex.sets}</div>
        <h1 class="h1" style="font-size:${ex.name.length > 16 ? 38 : ex.name.length > 11 ? 46 : 56}px;line-height:.95;margin:2px 0 0">${esc(ex.name)}</h1>
        <p class="muted" style="font-size:15px;line-height:1.45;margin:8px 0 0">${esc(ex.tip)}</p>
      </div>
      <div class="figure">${media}</div>
      <section class="card" style="text-align:center;padding:20px">
        <div class="eyebrow" style="font-size:13px">${isTime ? `Tijd · doel ${ex.target} s` : `Herhalingen · doel ${ex.target}`}${ex.per_side ? ' per kant' : ''}</div>
        ${isTime
          ? `<div class="num" id="val" style="font-size:96px;line-height:1;margin-top:8px">${mmss(ex.target)}</div>`
          : `<div class="counter"><button id="dec" aria-label="Eén minder">${ICON.minus}</button><div class="num" id="val">${value}</div><button id="inc" aria-label="Eén meer">${ICON.plus}</button></div>`}
        <div class="row" style="justify-content:center;flex-wrap:wrap;gap:8px;margin-top:14px">${chips}</div>
      </section>
      <div class="flow-bottom">
        <button class="btn big" id="main">${isTime ? 'Start timer' : 'Set klaar'}</button>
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
          $('#main').textContent = 'Klaar';
          clearInterval(flow.tick);
          const cd = countdown();
          flow.tick = setInterval(() => {
            updateElapsed();
            const el = (Date.now() - t0) / 1000, left = ex.target - el;
            $('#val').textContent = left > 0 ? mmss(Math.ceil(left)) : '+' + Math.floor(-left);
            $('#val').style.color = left > 0 ? '' : ACCENT;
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
          <text id="left" x="135" y="160" text-anchor="middle" font-family="Barlow Condensed, sans-serif" font-size="96" font-weight="800" fill="#F2F4FA">${mmss(total)}</text>
          <text x="135" y="192" text-anchor="middle" font-family="Barlow, sans-serif" font-size="14" fill="#A3A9BC" id="of">van ${mmss(total)}</text>
        </svg>
        <div class="row" style="margin-top:16px;gap:10px">
          <button class="chip" id="less" style="height:44px;padding:0 18px">−15 s</button>
          <button class="chip" id="more" style="height:44px;padding:0 18px">+15 s</button>
        </div>
      </div>
      <section class="card row" style="margin-top:8px">
        <div style="flex:1"><div class="eyebrow" style="font-size:13px">Hierna</div>
          <div class="num" style="font-size:26px;text-transform:uppercase;line-height:1.1">${esc(ex.name)} · set ${flow.s}</div></div>
        <div class="num accent" style="font-size:26px">${ex.kind === 'time' ? ex.target + ' s' : ex.target + '×'}</div>
      </section>
      <div class="flow-bottom">
        <button class="btn big ghost" id="skiprest">Rust overslaan</button>
        <div class="small muted" style="padding:10px">Piepjes vanaf 5 seconden, een lange piep bij 0</div>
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
      $('#left').textContent = mmss(Math.ceil(left));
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
