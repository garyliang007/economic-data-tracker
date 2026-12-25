{
const $ = (s, el = document) => el.querySelector(s), main = $('#main');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt()};`);
const COUNTRY = { us: 'United States', uk: 'United Kingdom', cn: 'China', commodities: 'Commodities', eu: 'EU and euro area' };
const MON = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
const FREQ = { D: 'Daily', W: 'Weekly', M: 'Monthly', Q: 'Quarterly' };
const SOURCE = { fred: 'FRED', worldbank: 'World Bank', eurostat: 'Eurostat', ecb: 'European Central Bank', ons: 'Office for National Statistics', boe: 'Bank of England', nbs: 'National Bureau of Statistics of China' };
let all = [], by = {}, redraw = [];

/* ---- numbers and dates ---- */
const fix = (v, dec) => { const s = Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }); return (v < 0 && /[1-9]/.test(s) ? '−' : '') + s; };
const suffix = u => u === '%' ? '%' : u === '% of GDP' ? '%' : '';
const val = (s, v = s.last) => v == null ? '–' : fix(v, s.dec) + suffix(s.unit);
const unit = s => suffix(s.unit) ? s.unit.slice(1).trim() : s.unit;
const when = (d, f) => { const [y, m, day] = d.split('-'); return f === 'Q' ? `Q${Math.ceil(m / 3)} ${y}` : f === 'M' ? `${MON[m - 1]} ${y}` : `${+day} ${MON[m - 1]} ${y}`; };
const pct = v => v == null ? '–' : `<span class="${v > 0 ? 'up' : v < 0 ? 'down' : ''}">${v > 0 ? '▲' : v < 0 ? '▼' : ''} ${fix(Math.abs(v), 1)}%</span>`;
const place = s => s.area || COUNTRY[s.region];
const full = s => s.region === 'commodities' ? s.name : `${place(s)}: ${s.name}`;
const time = d => Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10));

/* ---- history files, one per region, loaded when first needed ---- */
const files = {};
const history = async id => {
  const r = by[id].region;
  files[r] ??= fetch(`data/${r}.json`).then(x => { if (!x.ok) throw Error(x.status); return x.json(); })
    .then(a => Object.fromEntries(a.map(o => [o.id, o]))).catch(e => { delete files[r]; throw e; });
  const h = (await files[r])[id];
  return h.pts ??= h.d.map((d, i) => ({ d, t: time(d), v: h.v[i] }));
};
const since = (pts, years) => { if (!years) return pts; const e = new Date(pts.at(-1).t); e.setUTCFullYear(e.getUTCFullYear() - years); return pts.filter(p => p.t >= e); };

/* ---- charts ---- */
const ticks = (lo, hi, n = 5) => {
  const raw = (hi - lo) / n || 1, p = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].find(k => k * p >= raw) * p, out = [];
  for (let v = Math.floor(lo / step) * step; v < hi + step * .999; v += step) out.push(+v.toPrecision(12));
  return out;
};
const short = v => Math.abs(v) >= 1e4 ? fix(v / 1e3, v % 1e3 ? 1 : 0) + 'K' : fix(v, Number.isInteger(v) ? 0 : Math.min(3, String(v).split('.')[1].length));
const nearest = (pts, t) => { let a = 0, b = pts.length - 1; while (b - a > 1) { const m = a + b >> 1; pts[m].t < t ? a = m : b = m; } return t - pts[a].t < pts[b].t - t ? pts[a] : pts[b]; };
const path = (pts, x, y, step) => pts.map((p, i) => (i ? step ? `H${x(p.t).toFixed(1)}V` : 'L' + x(p.t).toFixed(1) + ',' : `M${x(p.t).toFixed(1)},`) + y(p.v).toFixed(1)).join('');

/* lines: [{s, pts, color}]. opt: {height, bars, zero, solid, fmt} */
function chart(box, lines, opt = {}) {
  let at = null;
  const fmt = opt.fmt || ((l, v) => val(l.s, v));
  const draw = () => {
    const W = box.clientWidth, H = box.clientHeight; if (!W || !H) return;
    const solid = opt.solid, m = solid ? { l: 0, r: 0, t: Math.min(opt.top() + 14, H * .75), b: 0 } : { l: 52, r: 12, t: 12, b: 28 };
    const every = lines.flatMap(l => l.pts), vs = every.map(p => p.v);
    let t0 = Math.min(...lines.map(l => l.pts[0].t)), t1 = Math.max(...lines.map(l => l.pts.at(-1).t));
    let lo = vs.reduce((a, b) => Math.min(a, b)), hi = vs.reduce((a, b) => Math.max(a, b));
    if (opt.zero || opt.bars || solid) { lo = Math.min(0, lo); hi = Math.max(0, hi); }
    const yt = solid ? [lo, hi] : ticks(lo, hi); lo = yt[0]; hi = yt.at(-1);
    const pad = opt.bars ? (W - m.l - m.r) / every.length / 2 : 0;
    const x = t => m.l + pad + (t - t0) / (t1 - t0 || 1) * (W - m.l - m.r - 2 * pad), y = v => m.t + (hi - v) / (hi - lo || 1) * (H - m.t - m.b);
    let g = '';
    if (!solid) {
      g += yt.map(v => `<line x1="${m.l}" x2="${W - m.r}" y1="${y(v)}" y2="${y(v)}" stroke="var(${v === 0 ? '--soft' : '--line'})"/><text x="${m.l - 8}" y="${y(v) + 4}" text-anchor="end">${short(v)}</text>`).join('');
      const y0 = new Date(t0).getUTCFullYear(), y1 = new Date(t1).getUTCFullYear(), months = (t1 - t0) / 2.63e9, room = Math.max(2, (W - m.l) / 90);
      if (months < 30) { const st = Math.ceil(months / room), a = new Date(t0); for (let k = 1; k <= months + 1; k += st) { const t = Date.UTC(a.getUTCFullYear(), a.getUTCMonth() + k); if (t <= t1 && x(t) < W - 40) g += `<text x="${x(t)}" y="${H - 6}" text-anchor="middle">${MON[new Date(t).getUTCMonth()]} ${new Date(t).getUTCFullYear()}</text>`; } }
      else { const st = [1, 2, 5, 10, 20].find(k => (y1 - y0) / k <= room) || 20; for (let k = Math.ceil(y0 / st) * st; k <= y1; k += st) { const t = Date.UTC(k, 0); if (t >= t0 && x(t) < W - 14) g += `<text x="${x(t)}" y="${H - 6}" text-anchor="middle">${k}</text>`; } }
    }
    for (const l of lines) {
      if (opt.bars) {
        const w = Math.min(24, Math.max(1, (W - m.l - m.r) / l.pts.length - 2));
        g += l.pts.map(p => { const a = y(Math.max(0, p.v)), h = Math.abs(y(p.v) - y(0)), r = Math.min(4, w / 2, h), X = x(p.t) - w / 2, s = p.v < 0 ? -1 : 1, b = y(0), e = y(p.v); return `<path d="M${X},${b}V${e + r * s}Q${X},${e} ${X + r},${e}H${X + w - r}Q${X + w},${e} ${X + w},${e + r * s}V${b}Z" fill="${l.color}"/>`; }).join('');
      } else {
        const d = path(l.pts, x, y, /policy|mro/.test(l.s.id));
        if (solid) g += `<path d="${d}V${y(0)}H${x(l.pts[0].t)}Z" fill="var(--hot)"/>`;
        else { if (lines.length === 1 && lo >= 0 && yt[0] === 0) g += `<path d="${d}V${y(0)}H${x(l.pts[0].t)}Z" fill="${l.color}" opacity=".1"/>`;
          const e = l.pts.at(-1); g += `<path d="${d}" fill="none" stroke="${l.color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${x(e.t)}" cy="${y(e.v)}" r="4" fill="${l.color}" stroke="var(--bg)" stroke-width="2"/>`; }
      }
    }
    let tip = '';
    if (at != null) {
      const near = lines.map(l => nearest(l.pts, at)), t = near.reduce((a, p) => Math.abs(p.t - at) < Math.abs(a - at) ? p.t : a, near[0].t), X = x(t);
      const shown = lines.map((l, i) => [l, near[i]]).filter(([l, p]) => Math.abs(p.t - t) < 1.1e10);
      g += `<line x1="${X}" x2="${X}" y1="${m.t}" y2="${H - m.b}" stroke="var(--ink)"/>` + shown.map(([l, p]) => `<circle cx="${x(p.t)}" cy="${y(p.v)}" r="5" fill="${solid ? 'var(--ink)' : l.color}" stroke="var(--bg)" stroke-width="2"/>`).join('');
      tip = `<div class="tip" style="${X > W / 2 ? `right:${W - X + 10}px` : `left:${X + 10}px`};top:${solid ? H - 46 : 8}px">${shown.map(([l, p]) => `<div>${lines.length > 1 ? `<i class="key" style="background:${l.color}"></i>` : ''}<b>${esc(fmt(l, p.v))}</b>${lines.length > 1 ? `<span>${esc(l.label || full(l.s))}</span>` : ''}<span class="soft">${when(p.d, l.s.freq)}</span></div>`).join('')}</div>`;
    }
    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" aria-hidden="true">${g}</svg>${tip}`;
    box._t = px => t0 + (px - m.l - pad) / (W - m.l - m.r - 2 * pad) * (t1 - t0);
  };
  if (opt.height) box.style.height = opt.height + 'px';
  box.tabIndex = 0; box.setAttribute('role', 'img');
  box.setAttribute('aria-label', lines.map(l => `${full(l.s)}, latest ${val(l.s)}`).join('; ') + '. Use the left and right arrow keys to read values.');
  const zone = opt.zone || box;
  zone.onpointermove = zone.onpointerdown = e => { at = box._t?.(e.clientX - box.getBoundingClientRect().left); draw(); };
  zone.onpointerleave = box.onblur = () => { at = null; draw(); };
  box.onkeydown = e => {
    const k = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (!k) return; e.preventDefault();
    const p = lines[0].pts, i = at == null ? p.length : p.indexOf(nearest(p, at)); at = p[Math.max(0, Math.min(p.length - 1, i + k))].t; draw();
  };
  redraw.push(draw); draw();
}
const spark = s => {
  const v = s.spark, lo = Math.min(...v), hi = Math.max(...v), n = v.length - 1 || 1, X = i => 3 + i / n * 88, Y = q => 25 - (q - lo) / (hi - lo || 1) * 22;
  return `<svg class="spark" viewBox="0 0 96 28" aria-hidden="true"><polyline points="${v.map((q, i) => X(i).toFixed(1) + ',' + Y(q).toFixed(1)).join(' ')}" fill="none" stroke="var(--soft)" stroke-width="1.5" stroke-linejoin="round"/><circle cx="${X(v.length - 1)}" cy="${Y(v.at(-1))}" r="3" fill="var(--c1)"/></svg>`;
};

/* ---- tables ---- */
const link = (s, text) => `<a href="#${s.id}">${esc(text ?? s.name)}</a>`;
const table = (list, price, naming = s => s.name) => `<table><thead><tr><th class="name">${price ? 'Price' : 'Indicator'}</th><th>Latest</th>${price ? '<th>Month</th><th>Year</th>' : '<th>Previous</th>'}<th class="opt">Trend</th><th${price ? ' class="opt"' : ''}>Date</th></tr></thead><tbody>${list.map(s => `<tr><td class="name">${link(s, naming(s))}<small>${esc(unit(s))}</small></td><td><b>${val(s)}</b></td>${price ? `<td>${pct(s.m1)}</td><td>${pct(s.y1)}</td>` : `<td>${val(s, s.prev)}</td>`}<td class="opt">${spark(s)}</td><td class="soft${price ? ' opt' : ''}">${when(s.date, s.freq)}</td></tr>`).join('')}</tbody></table>`;
const matrix = (rows, cols, find) => `<div class="scroll"><table class="matrix"><thead><tr><th class="name">Indicator</th>${cols.map(c => `<th>${esc(c[1])}</th>`).join('')}</tr></thead><tbody>${rows.map(([key, name]) => `<tr><td class="name">${esc(name)}</td>${cols.map(c => { const s = by[find(c[0], key)]; return `<td>${s ? link(s, val(s)) + `<small>${when(s.date, s.freq)}</small>` : '<span class="soft">–</span>'}</td>`; }).join('')}</tr>`).join('')}</tbody></table></div>`;
const groups = list => [...new Set(list.map(s => s.group))].map(g => [g, list.filter(s => s.group === g)]);

/* ---- pages ---- */
/* The lead story is the newest of these; the buttons offer the five newest. */
const LEADS = { 'us-gdp-qoq': 'Annualised US GDP growth', 'us-cpi': 'US inflation', 'us-core-pce': 'US core PCE inflation', 'us-unemp': 'US unemployment', 'us-policy': 'The top of the Fed\'s target range', 'ea-gdp-qoq': 'Euro area GDP growth', 'ea-cpi': 'Euro area inflation', 'ea-unemp': 'Euro area unemployment', 'ea-policy': 'The ECB deposit rate', 'uk-gdp-qoq': 'UK GDP growth', 'uk-cpi': 'UK inflation', 'uk-unemp': 'UK unemployment', 'uk-policy': 'Bank Rate', 'cn-gdp-yoy': 'China\'s annual GDP growth', 'cn-cpi': 'China\'s inflation', 'cn-unemp': 'China\'s urban unemployment', 'cn-pmi': 'China\'s manufacturing PMI' };
let hero;
const finding = (s, name) => {
  const a = val(s), b = val(s, s.prev), rate = /policy/.test(s.id);
  return rate ? `${name} is ${a}, ${s.last > s.prev ? 'up' : 'down'} from ${b}` : `${name} was ${a} in ${when(s.date, s.freq)}, ${a === b ? 'unchanged' : (s.last > s.prev ? 'up' : 'down') + ' from ' + b}`;
};
const heroYears = id => /gdp/.test(id) ? 5 : 10; // ten years of growth rates would show only the 2020 collapse
async function drawHero() {
  const id = hero, name = LEADS[id], s = by[id], root = $('.hero');
  root.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.value === hero));
  $('h1', root).textContent = finding(s, name);
  $('p', root).textContent = `${/policy/.test(id) ? 'In force since' : 'Published'} ${when(s.published, 'D')}. Source: ${SOURCE[s.source]}. The chart shows ${heroYears(id)} years.${/policy/.test(id) ? '' : ` Previous figure: ${when(s.prevDate, s.freq)}.`}`;
  const pts = since(await history(id), heroYears(id));
  if (hero === id && root.isConnected) { redraw = []; chart($('.plot', root), [{ s, pts, color: 'var(--hot)' }], { solid: true, zone: root, top: () => $('p', root).offsetTop + $('p', root).offsetHeight + $('.text', root).offsetTop }); }
}
const RANK = 'policy gdp-qoq gdp-yoy cpi core-cpi core-pce pce payrolls unemp wages pmi retail indpro ppi investment claims trade exports services sentiment starts newhomes durables jolts borrowing esi consumer m2 m3 debt budget'.split(' ');
const tail = s => s.id.slice(s.id.indexOf('-') + 1);
const BUTTON = s => LEADS[s.id].replace(/^The top of the Fed's target range$/, 'Fed rate').replace(/^The ECB deposit rate$/, 'ECB rate').replace('Annualised ', '').replace("China's", 'China').replace('manufacturing ', '');
const releases = list => `<table><thead><tr><th>Published</th><th class="name">Indicator</th><th>Latest</th><th>Previous</th></tr></thead><tbody>${list.map((s, i) => `<tr><td class="day">${i && list[i - 1].published === s.published ? '' : when(s.published, 'D').slice(0, -5)}</td><td class="name">${link(s, full(s))}<small>${/policy/.test(s.id) ? 'rate change' : when(s.date, s.freq)}${unit(s) ? ', ' + esc(unit(s)) : ''}</small></td><td><b>${val(s)}</b></td><td>${val(s, s.prev)}</td></tr>`).join('')}</tbody></table>`;
/* Commodities by the same rule as shares. World Bank prices are monthly averages, so only the month applies to them. */
const LIMIT = { d1: 3, w1: 6, m1: 10 };
function commodityMoves() {
  const hit = (s, k) => s[k] != null && Math.abs(s[k]) >= LIMIT[k], size = s => Math.max(...Object.keys(LIMIT).map(k => hit(s, k) ? Math.abs(s[k]) / LIMIT[k] : 0));
  const list = all.filter(s => s.region === 'commodities' && size(s)).sort((a, b) => size(b) - size(a));
  const cell = (s, k) => `<td>${s[k] == null ? '–' : hit(s, k) ? `<b>${pct(s[k])}</b>` : `<span class="soft">${s[k] > 0 ? '+' : s[k] < 0 ? '−' : ''}${fix(Math.abs(s[k]), 1)}%</span>`}</td>`;
  return (list.length ? `<table><thead><tr><th class="name">Commodity</th><th>Day</th><th>Week</th><th>Month</th></tr></thead><tbody>${list.map(s => `<tr><td class="name">${link(s)}<small>${when(s.date, s.freq)}${s.freq === 'M' ? ' average' : ''}, ${val(s)} ${esc(unit(s))}</small></td>${cell(s, 'd1')}${cell(s, 'w1')}${cell(s, 'm1')}</tr>`).join('')}</tbody></table>` : '<p>No commodity moved that much.</p>') +
    '<p class="soft small">Prices that moved at least 3% in a day, 6% in a week or 10% in a month, up or down, to the date shown. The moves that meet the rule are in bold. Metals, crops and other monthly averages are compared with the month before. <a href="#commodities">All commodities</a></p>';
}
/* Flagged shares from pipeline/moves.py; TradingView's table of every share until that has run. */
function shareMoves(box) {
  const m = MOVES, cell = (x, k) => `<td>${x[k] == null ? '–' : x.hit.includes(k) ? `<b>${pct(x[k])}</b>` : `<span class="soft">${x[k] > 0 ? '+' : ''}${fix(x[k], 1)}%</span>`}</td>`;
  if (!m.asOf) return widget(box, 'market-quotes', { showSymbolLogo: true, symbolsGroups: quoteGroups(STOCKS) }, 860, () => { box.innerHTML = `<h2>Share prices</h2><p>Quotes cannot load here. These links open them on TradingView:</p>${stockLinks(STOCKS)}`; });
  $('h2', box).insertAdjacentHTML('afterend', (m.moves.length ? `<table><thead><tr><th class="name">Share</th><th>Day</th><th>Week</th><th>Month</th></tr></thead><tbody>${m.moves.map(x => `<tr><td class="name"><a href="${symbolPage(x.symbol)}">${esc(x.name)}</a></td>${cell(x, 'day')}${cell(x, 'week')}${cell(x, 'month')}</tr>`).join('')}</tbody></table>` : `<p>None of the ${m.count} shares followed here moved that much.</p>`) +
    `<p class="soft small">Shares that moved at least ${m.limits.day}% in a day, ${m.limits.week}% in a week or ${m.limits.month}% in a month, up or down, at the close on ${when(m.asOf, 'D')}. The moves that meet the rule are in bold. ${m.missed.length ? `No figures for ${esc(m.missed.join(', '))}. ` : ''}Prices: Alpha Vantage. EU and UK shares are not checked. <a href="#stocks">All stocks</a></p>`);
}
const KEY = [['gdp-qoq', 'GDP growth, latest quarter'], ['cpi', 'Inflation'], ['core-cpi', 'Core inflation'], ['unemp', 'Unemployment'], ['policy', 'Central bank rate'], ['10y', '10-year government yield'], ['debt', 'Government debt to GDP']];
const PLACES = [['us', 'US'], ['ea', 'Euro area'], ['uk', 'UK'], ['de', 'Germany'], ['fr', 'France'], ['it', 'Italy'], ['es', 'Spain'], ['cn', 'China']];
const pages = {
  home() {
    const newest = (a, b) => b.published.localeCompare(a.published), leads = all.filter(s => LEADS[s.id] && s.published).sort(newest).slice(0, 5);
    if (!leads.some(s => s.id === hero)) hero = leads[0].id;
    const seen = {}, news = all.filter(s => s.published && RANK.includes(tail(s)) && !/^(de|fr|it|es|eu27)-/.test(s.id))
      .sort((a, b) => newest(a, b) || RANK.indexOf(tail(a)) - RANK.indexOf(tail(b)))
      .filter(s => { const k = s.id.split('-')[0] + s.published; return (seen[k] = (seen[k] || 0) + 1) <= 4; }).slice(0, 12);
    main.innerHTML = `<div class="hero"><div class="plot"></div><div class="text band"><div class="row">${leads.map(s => `<button value="${s.id}">${esc(BUTTON(s))}</button>`).join('')}</div><h1></h1><p class="soft"></p></div></div>
    <div class="band two"><section><h2>Latest releases</h2>${releases(news)}</section><div>${MOVES.asOf ? '<section id="moves"><h2>Unusual US share price moves</h2></section>' : ''}<section><h2>Unusual commodity moves</h2>${commodityMoves()}</section></div></div>
    ${MOVES.asOf ? '' : '<section class="band" id="moves"><h2>Share prices</h2></section>'}
    <section class="band"><h2>Major economies side by side</h2>${matrix(KEY, PLACES, (c, k) => k === 'policy' && /^(de|fr|it|es)$/.test(c) ? 'ea-policy' : `${c}-${k}`)}<p class="soft small">US GDP growth is an annualised quarterly rate; the others are not annualised. Germany, France, Italy and Spain share the ECB rate. China's unemployment rate is urban only.</p></section>`;
    $('.hero').addEventListener('click', e => { if (e.target.value) { hero = e.target.value; drawHero(); } });
    shareMoves($('#moves'));
    return drawHero();
  },
  commodities() { region('commodities', 'Commodities', 'US oil and fuel prices are daily spot prices. The rest are World Bank monthly averages.', true); },
  us() { region('us', 'United States', 'Growth, prices, jobs, interest rates, trade, housing and public finances.'); },
  uk() { region('uk', 'United Kingdom', 'Growth, prices, jobs, interest rates, trade and public finances.'); },
  cn() { region('cn', 'China', 'Growth, prices, jobs, business surveys, money, trade and property, from the National Bureau of Statistics.'); },
  stocks,
  eu() {
    const list = all.filter(s => s.region === 'eu'), cols = [['ea', 'Euro area'], ['eu27', 'EU27'], ['de', 'Germany'], ['fr', 'France'], ['it', 'Italy'], ['es', 'Spain']];
    const multi = list.filter(s => s.source === 'eurostat'), rest = list.filter(s => s.source !== 'eurostat');
    main.innerHTML = head('EU and euro area', 'Eurostat figures for the EU, the euro area and its four largest economies, with ECB interest rates and exchange rates.') +
      groups(multi).map(([g, l]) => `<section class="band"><h2>${esc(g)}</h2>${matrix([...new Map(l.map(s => [s.id.slice(s.id.indexOf('-') + 1), s.name]))], cols, (c, k) => `${c}-${k}`)}</section>`).join('') +
      `<div class="band two">${groups(rest).map(([g, l]) => `<section><h2>${g === 'Currency' ? 'Euro exchange rates' : 'ECB rates and money'}</h2>${table(l, l[0].kind === 'price')}</section>`).join('')}</div>`;
  },
  compare
};
const head = (t, p) => `<div class="band head"><h1>${esc(t)}</h1><p class="soft">${esc(p)}</p></div>`;
const region = (r, title, text, price) => { main.innerHTML = head(title, text) + `<div class="band two">${groups(all.filter(s => s.region === r)).map(([g, l]) => `<section><h2>${esc(g)}</h2>${table(l, price)}</section>`).join('')}</div>`; };

const RANGES = [[1, '1 year'], [5, '5 years'], [10, '10 years'], [0, 'All']];
const ranges = cur => RANGES.map(r => `<button data-y="${r[0]}" aria-pressed="${r[0] === cur}">${r[1]}</button>`).join('');

async function series(id) {
  const s = by[id], pts = await history(id); if (location.hash.slice(1) !== id) return;
  let years = s.freq === 'Q' ? 10 : 5, bars = /qoq|mom$|payrolls|borrowing|budget|us-retail|us-durables|us-spending/.test(id);
  const change = s.prev == null ? '' : s.kind === 'price' ? `<div><dt>Month</dt><dd>${pct(s.m1)}</dd></div><div><dt>Year</dt><dd>${pct(s.y1)}</dd></div>` : `<div><dt>Previous</dt><dd>${val(s, s.prev)} <span class="soft">${when(s.prevDate, s.freq)}</span></dd></div>`;
  const kin = all.filter(o => o !== s && (s.region === 'eu' && s.source === 'eurostat' ? o.region === 'eu' && o.id.slice(o.id.indexOf('-')) === id.slice(id.indexOf('-')) : o.region === s.region && o.group === s.group && o.source !== 'eurostat')).slice(0, 8);
  main.innerHTML = `<div class="band head"><p class="soft"><a href="#${s.region}">${esc(COUNTRY[s.region])}</a></p><h1>${esc(full(s))}</h1>${s.note ? `<p>${esc(s.note)}</p>` : ''}
    <div class="now"><div class="big">${val(s)}${unit(s) ? `<small>${esc(unit(s))}</small>` : ''}</div><dl><div><dt>Date</dt><dd>${when(s.date, s.freq)}</dd></div>${change}<div><dt>Highest since ${s.start.slice(0, 4)}</dt><dd>${val(s, s.hi)} <span class="soft">${when(s.hiDate, s.freq)}</span></dd></div><div><dt>Lowest since ${s.start.slice(0, 4)}</dt><dd>${val(s, s.lo)} <span class="soft">${when(s.loDate, s.freq)}</span></dd></div></dl></div>
    ${s.stale ? '<p>The last update of this series failed, so newer figures may exist at the source.</p>' : ''}
    <div class="row" id="ctl">${ranges(years)}<button data-bars aria-pressed="${bars}">Columns</button><button data-add>Compare</button><button data-copy>Copy as CSV</button></div>
    <div class="chart"></div>
    <p class="soft small">${FREQ[s.freq]}. Source: <a href="${esc(s.link)}">${SOURCE[s.source]}</a>.${s.freq === 'D' ? ' Daily figures older than ten years are shown weekly.' : ''}</p>
    <details><summary>Table of values</summary><div class="long"></div></details></div>
    ${kin.length ? `<section class="band"><h2>Related</h2>${table(kin, kin.every(o => o.kind === 'price'), s.region === 'eu' ? full : undefined)}</section>` : ''}`;
  const draw = () => { redraw = []; const p = since(pts, years); $('#ctl [data-bars]').hidden = p.length > 160; chart($('.chart'), [{ s, pts: p, color: 'var(--c1)' }], { height: 380, bars: bars && p.length <= 160 }); };
  $('#ctl').onclick = async e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.y) { years = +b.dataset.y; $('#ctl').querySelectorAll('[data-y]').forEach(o => o.setAttribute('aria-pressed', o === b)); draw(); }
    else if ('bars' in b.dataset) { bars = !bars; b.setAttribute('aria-pressed', bars); draw(); }
    else if ('add' in b.dataset) { if (!picked.includes(id)) picked = [...picked.slice(-3), id]; keep(); location.hash = 'compare'; }
    else { try { await navigator.clipboard.writeText('date,value\n' + pts.map(p => p.d + ',' + p.v).join('\n')); b.textContent = 'Copied'; } catch { b.textContent = 'Copy blocked by the browser'; } }
  };
  $('details').ontoggle = () => { const el = $('.long'); if (!el.innerHTML) el.innerHTML = `<table><thead><tr><th class="name">Date</th><th>${esc(s.unit)}</th></tr></thead><tbody>${pts.slice(-400).reverse().map(p => `<tr><td class="name">${when(p.d, s.freq)}</td><td>${val(s, p.v)}</td></tr>`).join('')}</tbody></table>${pts.length > 400 ? '<p class="soft small">The newest 400 values. Copy as CSV has all of them.</p>' : ''}`; };
  draw();
}

/* ---- compare: up to four series; one panel per unit, never two scales on one chart ---- */
const PRESETS = [['Inflation', ['us-cpi', 'ea-cpi', 'uk-cpi', 'cn-cpi']], ['Central bank rates', ['us-policy', 'ea-policy', 'uk-policy']], ['Unemployment', ['us-unemp', 'ea-unemp', 'uk-unemp', 'cn-unemp']], ['10-year yields', ['us-10y', 'de-10y', 'uk-10y']], ['Oil and gold', ['brent', 'gold']], ['Industrial metals', ['copper', 'aluminium', 'iron-ore', 'nickel']]];
let picked = PRESETS[0][1], span = 10;
try { const o = JSON.parse(localStorage.getItem('compare')); if (Array.isArray(o)) picked = o.slice(0, 4); } catch {}
const keep = () => { try { localStorage.setItem('compare', JSON.stringify(picked)); } catch {} };
async function compare() {
  picked = picked.filter(i => by[i]);
  main.innerHTML = head('Compare indicators', 'Put up to four series together. Prices are shown as the change since the start of the period; series in different units get their own chart.') +
    `<div class="band"><div class="row" id="pre" style="margin-top:20px">${PRESETS.map((p, i) => `<button data-p="${i}">${p[0]}</button>`).join('')}</div>
    <div class="row" id="ctl" style="margin-top:8px">${ranges(span)}<select id="add" aria-label="Add a series"><option value="">Add a series</option>${Object.entries(COUNTRY).map(([r, n]) => `<optgroup label="${esc(n)}">${all.filter(s => s.region === r).map(s => `<option value="${s.id}">${esc(r === 'eu' ? full(s) : s.name)}</option>`).join('')}</optgroup>`).join('')}</select></div>
    <ul class="legend"></ul><div id="panels"></div></div>`;
  $('#add').style.maxWidth = '100%';
  const color = {}, set = async () => {
    keep(); redraw = [];
    for (const k in color) if (!picked.includes(k)) delete color[k];
    for (const k of picked) color[k] ??= [1, 2, 3, 4].map(n => `var(--c${n})`).find(c => !Object.values(color).includes(c));
    main.querySelectorAll('#pre button').forEach((b, i) => b.setAttribute('aria-pressed', PRESETS[i][1].join() === picked.join()));
    $('#add').disabled = picked.length > 3;
    $('.legend').innerHTML = picked.map(k => `<li><i class="key" style="background:${color[k]}"></i>${link(by[k], full(by[k]))} <b>${val(by[k])}</b><button data-x="${k}" aria-label="Remove ${esc(full(by[k]))}">Remove</button></li>`).join('');
    const ids = [...picked], hs = await Promise.all(ids.map(history)), panels = $('#panels');
    if (!panels || ids.join() !== picked.join()) return;
    if (!ids.length) { panels.innerHTML = '<p class="soft">Choose a set above or add a series.</p>'; return; }
    const end = Math.max(...hs.map(h => h.at(-1).t)), from = new Date(end); from.setUTCFullYear(from.getUTCFullYear() - span);
    const start = span ? +from : Math.max(...hs.map(h => h[0].t)), by2 = {};
    ids.forEach((k, i) => {
      const s = by[k], price = s.kind === 'price'; let pts = hs[i].filter(p => p.t >= start); if (!pts.length) return;
      if (price) { const b = pts.find(p => p.v > 0).v; pts = pts.map(p => ({ ...p, v: (p.v / b - 1) * 100 })); }
      (by2[price ? 'Price change since the start of the period, %' : s.unit] ??= []).push({ s, pts, color: color[k], price });
    });
    panels.innerHTML = Object.keys(by2).map(u => `<h3 style="margin-top:22px">${esc(u)}</h3><div class="chart"></div>`).join('');
    Object.values(by2).forEach((lines, i) => chart(panels.querySelectorAll('.chart')[i], lines, { height: Object.keys(by2).length > 1 ? 260 : 420, fmt: (l, v) => l.price ? fix(v, 1) + '%' : val(l.s, v) }));
  };
  $('#pre').onclick = e => { const p = PRESETS[e.target.dataset.p]; if (p) { picked = p[1].filter(i => by[i]); for (const k in color) delete color[k]; set(); } };
  $('#ctl').onclick = e => { const y = e.target.dataset.y; if (y) { span = +y; $('#ctl').querySelectorAll('[data-y]').forEach(o => o.setAttribute('aria-pressed', o === e.target)); set(); } };
  $('#add').onchange = e => { const v = e.target.value; e.target.value = ''; if (v && !picked.includes(v) && picked.length < 4) { picked = [...picked, v]; set(); } };
  $('.legend').onclick = e => { const x = e.target.dataset.x; if (x) { picked = picked.filter(k => k !== x); set(); } };
  return set();
}

/* ---- Stocks: TradingView's free widgets, because share prices may not be republished from other free sources ---- */
let STOCKS = [], MOVES = {};
const tradingView = 'https://www.tradingview.com/';
const symbolPage = s => `${tradingView}symbols/${s.replace(':', '-')}/`;
const dark = () => { const t = document.documentElement.dataset.theme; return t ? t === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches; };
function widget(box, name, config, height, failed) {
  const wrap = document.createElement('div'), inner = document.createElement('div'), by = document.createElement('div'), js = document.createElement('script');
  wrap.className = 'tradingview-widget-container'; wrap.style.height = height + 'px';
  inner.className = 'tradingview-widget-container__widget'; inner.style.height = height - 32 + 'px';
  by.className = 'tradingview-widget-copyright small';
  by.innerHTML = `<a href="${tradingView}" rel="noopener nofollow" target="_blank">Track all markets on TradingView</a>`;
  js.src = `https://s3.tradingview.com/external-embedding/embed-widget-${name}.js`; js.async = true; js.onerror = failed;
  js.textContent = JSON.stringify({ width: '100%', height: height - 32, locale: 'en', colorTheme: dark() ? 'dark' : 'light', isTransparent: true, ...config });
  wrap.append(inner, by, js); box.append(wrap);
}
const stockLinks = groups => groups.map(g => `<div><h3>${esc(g.group)}</h3><p>${g.stocks.map(s => `<a href="${symbolPage(s.symbol)}">${esc(s.name)}</a>`).join(', ')}</p></div>`).join('');
const quoteGroups = groups => groups.map(g => ({ name: g.group, symbols: g.stocks.map(s => ({ name: s.symbol, displayName: s.name })) }));
const MARKETS = {
  us: ['United States', 'Large technology companies, the major banks and industrial companies, in US dollars. Anthropic has traded only since November 2026, so its longer periods are short.'],
  eu: ['European Union', 'Prices from each company\'s home exchange, in euros. Novo Nordisk is in Danish kroner.'],
  uk: ['United Kingdom', 'Prices in pence from Turquoise, a second London trading venue, because the London Stock Exchange\\'s own quotes are not in the free service used here. They can differ slightly from the main exchange.'],
};
let market = 'us';
function stocks() {
  main.innerHTML = head('Stocks', 'Major US, EU and UK companies. Quotes come from TradingView and are delayed.') +
    `<div class="band"><div class="row" id="markets" style="margin-top:20px">${Object.keys(MARKETS).map(k => `<button value="${k}">${MARKETS[k][0]}</button>`).join('')}</div><p class="soft" id="about"></p></div><div class="band quotes"></div>`;
  const show = () => {
    const groups = STOCKS.filter(g => g.region === market), list = groups.flatMap(g => g.stocks), box = $('.quotes');
    $('#markets').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.value === market));
    $('#about').textContent = MARKETS[market][1];
    box.innerHTML = '<div id="chart"></div><div id="table"></div>';
    const chart = $('#chart'), failed = () => { if (chart.isConnected) box.innerHTML = `<p>Stock quotes cannot load here. They need a page that can reach TradingView. These links open each quote there:</p>${stockLinks(groups)}`; };
    widget(chart, 'symbol-overview', { symbols: list.map(s => [s.name, s.symbol + '|12M']), chartOnly: false, chartType: 'area', scaleMode: 'Percentage', changeMode: 'price-and-percent', dateRanges: ['1m|1D', '3m|1D', '12m|1D', '60m|1W', 'all|1M'], lineColor: '#ff4a1c', topColor: 'rgba(255,74,28,.35)', bottomColor: 'rgba(255,74,28,0)', lineWidth: 2, hideDateRanges: false, hideMarketStatus: false, hideSymbolLogo: false }, 540, failed);
    widget($('#table'), 'market-quotes', { showSymbolLogo: true, symbolsGroups: quoteGroups(groups) }, 120 + 36 * (list.length + groups.length), failed);
  };
  $('#markets').onclick = e => { if (e.target.value) { market = e.target.value; show(); } };
  show();
}

/* ---- start ---- */
async function route(first) {
  const h = location.hash.slice(1) || 'home', known = pages[h] || by[h];
  redraw = [];
  const sec = pages[h] ? h : by[h]?.region || 'home';
  document.querySelectorAll('nav a').forEach(a => a.hash === '#' + sec ? (a.setAttribute('aria-current', 'page'), a.parentNode.scrollTo({ left: a.offsetLeft - a.parentNode.offsetLeft - 40 })) : a.removeAttribute('aria-current'));
  document.title = (by[h] ? full(by[h]) : pages[h] && h !== 'home' ? { compare: 'Compare', stocks: 'Stocks' }[h] || COUNTRY[h] : '') ? `${by[h] ? full(by[h]) : COUNTRY[h] || { stocks: 'Stocks' }[h] || 'Compare'} | Economic data tracker` : 'Economic data tracker';
  try { await (by[h] ? series(h) : (pages[h] || pages.home)()); }
  catch (e) { console.error(e); main.insertAdjacentHTML('afterbegin', '<p class="band wait">The history for this page did not load. Reload to try again.</p>'); }
  if (first !== true) { scrollTo(0, 0); main.focus({ preventScroll: true }); }
}
let timer; const ro = new ResizeObserver(() => { clearTimeout(timer); timer = setTimeout(() => redraw.forEach(f => f()), 60); });
const load = f => fetch(`data/${f}.json`).then(r => { if (!r.ok) throw Error(r.status); return r.json(); });
Promise.all([load('index'), load('stocks'), load('moves').catch(() => ({}))]).then(([j, st, mv]) => {
  STOCKS = st; MOVES = mv;
  all = j.series; by = Object.fromEntries(all.map(s => [s.id, s]));
  $('#names').innerHTML = all.map(s => `<option value="${esc(full(s))}">`).join('');
  $('#built').textContent = `Last updated ${new Date(j.built).toLocaleString('en-GB', { dateStyle: 'long', timeStyle: 'short' })}, your time.`;
  const go = strict => { const q = $('#q').value.trim().toLowerCase(); if (!q) return; const s = all.find(s => full(s).toLowerCase() === q) || !strict && all.find(s => q.split(/\s+/).every(w => (full(s) + ' ' + s.id).toLowerCase().includes(w))); if (s) { $('#q').value = ''; location.hash = s.id; } else if (!strict) $('#q').select(); };
  $('#find').onsubmit = e => { e.preventDefault(); go(false); };
  $('#q').oninput = () => go(true);
  addEventListener('hashchange', route); ro.observe(main); route(true);
}).catch(e => { console.error(e); main.innerHTML = '<p class="band wait">The data did not load. Reload to try again.</p>'; });
}
