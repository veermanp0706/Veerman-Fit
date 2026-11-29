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
  const ROUTES = { vandaag: renderToday, training: renderTraining, voeding: renderVoeding, inzicht: renderInsight, instellingen: renderSettings };
  let flow = null; // actieve training

  function route() {
    if (flow) return;
    const name = (location.hash || '#vandaag').slice(1);
    const fn = ROUTES[name] || renderToday;
    document.querySelectorAll('#tabs a').forEach((a) => a.classList.toggle('on', a.dataset.tab === name));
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
        <div style="margin-top:6px">${lineChart([{ pts: f.ma, color: VIOLET, width: 2.5 }, { pts: w.ma, color: ACCENT }], { h: 56 })}</div>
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
        <div class="between"><div class="eyebrow">${esc(p.day_name)}</div>
          <span class="pill">${d.trained_today ? 'GEDAAN ✓' : `${p.minutes} MIN · NIV. ${p.level}`}</span></div>
        <div class="list" style="margin-top:10px">${list}</div>
        <button class="btn ${d.trained_today ? 'ghost' : ''}" id="start" style="margin-top:12px">${d.trained_today ? 'Nog een training' : 'Start training'}</button>
      </section>
      ${health}`;
    $('#start').onclick = startWorkout;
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
    const recent = d.recent.length ? d.recent.map((r) => {
      const dt = parseDay(r.day);
      return `<div class="item"><span class="grow">${DAYS[dt.getDay()].toLowerCase()} ${dt.getDate()} ${MONTHS[dt.getMonth()]}<span class="small muted" style="display:block">${esc(r.day_name || 'niveau ' + r.level)}</span></span>
        <span class="val">${r.reps} herh. · ${mmss(r.duration_s || 0)}</span><span style="width:20px;text-align:right" class="${r.met ? 'accent' : 'muted'}">${r.met ? '✓' : '·'}</span></div>`;
    }).join('') : '<p class="muted small">Nog geen trainingen.</p>';

    view.innerHTML = `
      <header><div class="eyebrow">Programma</div><h1 class="h1">Training</h1></header>
      <section class="card">
        <div class="between"><div class="eyebrow">${esc(d.plan.day_name)}</div><span class="pill">${d.plan.minutes} MIN · NIV. ${d.plan.level}</span></div>
        <p class="small muted" style="margin:6px 0 0">Tik op een oefening voor uitleg, of op ⇄ om hem te wisselen voor een andere uit dezelfde groep.</p>
        <div class="list" style="margin-top:6px">${d.plan.exercises.map((ex, i) => `<div class="item" style="align-items:center"><span class="n">${String(i + 1).padStart(2, '0')}</span><button class="grow" data-info="${esc(ex.key)}" style="all:unset;flex:1;cursor:pointer">${esc(ex.name)}<span class="small muted" style="display:block">${esc(d.groups[ex.group] || '')}</span></button><span class="val">${setsText(ex)}</span><button class="icon-btn" data-swap="${i}" aria-label="Wissel ${esc(ex.name)}" style="width:36px;height:36px;border-radius:11px">${ICON_SWAP}</button></div>`).join('')}</div>
        <button class="btn" id="start" style="margin-top:12px">Start training</button>
      </section>
      <section class="card soft"><div class="eyebrow">Alle oefeningen</div>
        <p class="small muted" style="margin:6px 0 8px">${Object.values(d.library).reduce((a, l) => a + l.length, 0)} oefeningen zonder hulpmiddelen, uit de trainingsprogramma's van het Amerikaanse leger en de mariniers. Tik op een oefening voor uitleg en animatie.</p>
        ${Object.entries(d.library).map(([g, list]) => `<details style="border-top:1px solid var(--line-2);padding:8px 0"><summary style="cursor:pointer">${esc(d.groups[g])} <span class="muted small">(${list.length})</span></summary>
          <div class="list" style="margin-top:6px">${list.map((e) => `<button class="item" data-info="${esc(e.key)}" style="all:unset;box-sizing:border-box;width:100%;display:flex;gap:12px;padding:9px 0;border-top:1px solid var(--line-2);cursor:pointer;align-items:center"><span class="grow">${esc(e.name)}</span><span class="val">${'●'.repeat(e.level)}${'○'.repeat(5 - e.level)}</span><span class="muted" aria-hidden="true">›</span></button>`).join('')}</div></details>`).join('')}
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
      b.onclick = async () => { try { await api('api/training/wissel', { index: +b.dataset.swap }); renderTraining(); } catch (e) { toast(e.message); } };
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
  async function renderVoeding() {
    view.innerHTML = `
      <header><div class="eyebrow">Fase 2</div><h1 class="h1">Voeding</h1></header>
      <section class="card"><p style="margin:0 0 8px">Hier komen straks je vaste avondmaaltijden, het weekmenu en de boodschappenlijst.</p>
        <p class="muted small" style="margin:0">Je voedingswaarden uit Lifesum worden nu al bewaard bij elke import en sync.</p></section>`;
  }

  // ---------- inzicht ----------
  let insightPeriod = 'jaar', insightExercise = 'pushups';
  async function renderInsight() {
    const d = await api('api/inzicht?periode=' + insightPeriod);
    const w = d.weight, f = d.bodyfat;
    const label = { maand: 'deze maand', jaar: 'dit jaar', alles: 'in totaal' }[d.period];
    let axis = '';
    if (w.points.length > 1) {
      const a = parseDay(w.points[0][0]), b = parseDay(w.points[w.points.length - 1][0]);
      const ticks = 5;
      axis = Array.from({ length: ticks }, (_, i) => {
        const t = new Date(a.getTime() + (b - a) * i / (ticks - 1));
        return `<span>${d.period === 'maand' ? t.getDate() + ' ' : ''}${MONTHS[t.getMonth()]}${d.period === 'alles' ? " '" + String(t.getFullYear()).slice(2) : ''}</span>`;
      }).join('');
    }
    const cells = d.consistency.cells.map((c) => `<div style="border-radius:5px;background:${c === null ? 'transparent' : c ? ACCENT : 'rgba(255,255,255,0.08)'}"></div>`).join('');
    const ex = d.exercises;
    if (!ex.series[insightExercise]) insightExercise = Object.keys(ex.series)[0] || '';
    const sr = ex.series[insightExercise] || Array(ex.weeks).fill(null);
    const max = Math.max(1, ...sr.filter((v) => v != null));
    const bars = sr.map((v, i) => `
      <div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:4px;height:100%">
        <div class="num small muted" style="font-size:13px">${v ?? ''}</div>
        <div style="width:100%;border-radius:6px;height:${v == null ? 3 : Math.round(v / max * 80)}px;background:${i === sr.length - 1 ? ACCENT : 'rgba(255,255,255,0.18)'}"></div></div>`).join('');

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
        <div style="margin-top:12px">${lineChart([
          { pts: w.points, color: ACCENT, width: 1.5, opacity: 0.3 },
          { pts: w.ma, color: ACCENT, scaleFrom: w.points },
          { pts: f.ma, color: VIOLET }], { h: 170 })}</div>
        <div class="between small muted" style="margin-top:6px;font-size:12px">${axis}</div>
        <div class="small muted" style="margin-top:8px;font-size:12px">Dikke lijn: gemiddelde over ${d.window || 7} dagen</div>`}
      </section>
      <section class="card soft">
        <div class="between"><div class="eyebrow">12 weken</div><div class="num" style="font-size:22px;white-space:nowrap">${nl(d.consistency.per_week)} <span class="muted" style="font-size:13px">DAGEN/WEEK</span></div></div>
        <div style="display:grid;grid-template-columns:repeat(12,minmax(0,1fr));grid-auto-flow:column;grid-template-rows:repeat(7,18px);gap:4px;margin-top:12px" role="img" aria-label="Trainingsdagen in de laatste 12 weken">${cells}</div>
      </section>
      <section class="card soft">
        <div class="eyebrow">Per oefening</div>
        <div class="chips" style="margin-top:10px">${Object.keys(ex.names).map((k) => `<button class="chip ${k === insightExercise ? 'on' : ''}" data-ex="${k}">${esc(ex.names[k])}</button>`).join('')}</div>
        <div style="display:flex;align-items:flex-end;gap:8px;height:110px;margin-top:14px" role="img" aria-label="Beste set per week">${bars}</div>
        <div class="small muted" style="margin-top:8px;font-size:12px">Beste set per week (${ex.kinds[insightExercise] === 'time' ? 'seconden' : 'herhalingen'}) · laatste 8 weken</div>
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
  function beep(freq = 880, ms = 150) {
    if (!audio) return;
    const o = audio.createOscillator(), g = audio.createGain();
    o.frequency.value = freq; o.connect(g); g.connect(audio.destination);
    g.gain.setValueAtTime(0.25, audio.currentTime);
    g.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + ms / 1000);
    o.start(); o.stop(audio.currentTime + ms / 1000);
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

  function stopTimers() { if (flow && flow.tick) { clearInterval(flow.tick); flow.tick = null; } }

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
      $('#main').onclick = () => completeSet(ex, value);
    } else {
      $('#main').onclick = () => {
        if (!running) {
          running = true; t0 = Date.now();
          $('#main').textContent = 'Klaar';
          clearInterval(flow.tick);
          let warned = false;
          flow.tick = setInterval(() => {
            updateElapsed();
            const el = (Date.now() - t0) / 1000, left = ex.target - el;
            $('#val').textContent = left > 0 ? mmss(Math.ceil(left)) : '+' + Math.floor(-left);
            $('#val').style.color = left > 0 ? '' : ACCENT;
            if (!warned && left <= 0) { warned = true; beep(1046, 400); }
          }, 250);
        } else {
          completeSet(ex, Math.round((Date.now() - t0) / 1000));
        }
      };
    }
    $('#skip').onclick = () => { flow.i += 1; flow.s = 1; next(true); };
    const sw = $('#swap');
    if (sw) sw.onclick = async () => {
      try {
        const plan = await api('api/training/wissel', { index: flow.i });
        flow.plan.exercises[flow.i] = plan.exercises[flow.i];
        renderWork();
      } catch (e) { toast(e.message); }
    };
  }

  async function completeSet(ex, value) {
    stopTimers();
    try {
      await api('api/training/set', { session_id: flow.sid, exercise: ex.key, set_no: flow.s, value });
    } catch (e) { toast('Opslaan mislukt: ' + e.message); }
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
    let total = flow.plan.rest_s, end = Date.now() + total * 1000, warned = false;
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
        <div class="small muted" style="padding:10px">Een piepje 3 seconden voor het einde</div>
      </div>`;
    bindTop();
    const tick = () => {
      updateElapsed();
      const left = Math.max(0, (end - Date.now()) / 1000);
      $('#left').textContent = mmss(Math.ceil(left));
      $('#arc').setAttribute('stroke-dasharray', `${(left / total) * C} ${C}`);
      if (!warned && left <= 3) { warned = true; beep(880, 150); }
      if (left <= 0) { beep(1318, 350); renderWork(); }
    };
    flow.tick = setInterval(tick, 200);
    const adjust = (s) => { end += s * 1000; total = Math.max(5, total + s); $('#of').textContent = 'van ' + mmss(total); if (s > 0) warned = false; };
    $('#less').onclick = () => adjust(-15);
    $('#more').onclick = () => adjust(15);
    $('#skiprest').onclick = () => renderWork();
  }

  async function finishWorkout() {
    stopTimers();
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
