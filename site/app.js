// ExoLife explorer. No build step and no dependencies: plain SVG and DOM.
// Planet names come from an external catalog, so they are only ever inserted with textContent.

const SVG = "http://www.w3.org/2000/svg";
const SIZE_GROUPS = [
  { label: "Rocky (up to 1.6× Earth)", color: "var(--series-1)" },
  { label: "Sub-Neptune (1.6–4×)", color: "var(--series-2)" },
  { label: "Neptune-size and giants", color: "var(--series-3)" },
];
const METHODS = [
  { key: "Transit", label: "Transit", color: "var(--series-1)" },
  { key: "Radial Velocity", label: "Radial velocity", color: "var(--series-2)" },
  { key: "Other", label: "Imaging, microlensing and others", color: "var(--series-3)" },
];
const SOLAR_SYSTEM = [
  { name: "Venus", insol: 1.91 },
  { name: "Earth", insol: 1.0 },
  { name: "Mars", insol: 0.43 },
];
const SUN_TEFF = 5772;

let planets = [];
let hzCurves = null;
let zoom = "hz";
let sort = { key: "esi", dir: -1 };

const $ = (id) => document.getElementById(id);
const nf = (digits) => new Intl.NumberFormat("en-US", { maximumFractionDigits: digits, minimumFractionDigits: digits });
const fmt = (v, digits = 2) => (v == null ? "–" : nf(digits).format(v));

function svgEl(tag, attrs = {}, parent) {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (parent) parent.appendChild(node);
  return node;
}

function htmlEl(tag, props = {}, parent) {
  const node = document.createElement(tag);
  Object.assign(node, props);
  if (parent) parent.appendChild(node);
  return node;
}

function sizeGroup(p) {
  if (p.size === "rocky") return 0;
  if (p.size === "sub-Neptune") return 1;
  if (p.size === "Neptune-like" || p.size === "gas giant") return 2;
  return -1;
}

function compact(v) {
  if (v >= 1000) return `${nf(0).format(v / 1000)}K`;
  return String(v);
}

// ---------- tooltip ----------
const tooltip = $("tooltip");

function showTooltip(event, title, rows) {
  tooltip.replaceChildren();
  htmlEl("div", { className: "tt-title", textContent: title }, tooltip);
  for (const r of rows) {
    const row = htmlEl("div", { className: "row" }, tooltip);
    const name = htmlEl("span", {}, row);
    if (r.color) {
      const key = htmlEl("span", { className: "key" }, name);
      key.style.background = r.color;
    }
    name.appendChild(document.createTextNode(r.label));
    htmlEl("b", { textContent: r.value }, row);
  }
  tooltip.hidden = false;
  const pad = 14;
  const { innerWidth: vw, innerHeight: vh } = window;
  const box = tooltip.getBoundingClientRect();
  let x = event.clientX + pad;
  let y = event.clientY + pad;
  if (x + box.width > vw - 8) x = event.clientX - box.width - pad;
  if (y + box.height > vh - 8) y = event.clientY - box.height - pad;
  tooltip.style.left = `${Math.max(8, x)}px`;
  tooltip.style.top = `${Math.max(8, y)}px`;
}

const hideTooltip = () => { tooltip.hidden = true; };

// ---------- tiles ----------
function renderTiles() {
  const habitable = planets.filter((p) => p.habitable);
  const nearest = habitable.filter((p) => p.dist_ly != null).sort((a, b) => a.dist_ly - b.dist_ly)[0];
  $("t-count").textContent = nf(0).format(planets.length);
  $("t-hab").textContent = nf(0).format(habitable.length);
  $("t-jwst").textContent = nf(0).format(habitable.filter((p) => p.jwst).length);
  if (nearest) {
    $("t-near").textContent = `${fmt(nearest.dist_ly, 1)} ly`;
    $("t-near-sub").textContent = nearest.name;
  }
}

// ---------- habitable zone chart ----------
function renderLegend(container, items, shape = "") {
  container.replaceChildren();
  for (const item of items) {
    const span = htmlEl("span", {}, container);
    const swatch = htmlEl("i", { className: shape }, span);
    if (item.color) swatch.style.background = item.color;
    if (item.className) swatch.className = item.className;
    if (item.bg) swatch.style.background = item.bg;
    span.appendChild(document.createTextNode(item.label));
  }
}

function renderHZ() {
  const root = $("hz-chart");
  root.replaceChildren();
  const W = Math.max(320, root.clientWidth);
  const H = Math.round(Math.min(560, Math.max(340, W * 0.55)));
  const m = { l: 60, r: zoom === "hz" && W > 600 ? 96 : 16, t: 28, b: 48 };
  const dom = zoom === "hz"
    ? { x: [6, 0.08], y: [2300, 7400], xt: [5, 2, 1, 0.5, 0.2, 0.1], yt: [3000, 4000, 5000, 6000, 7000] }
    : { x: [30000, 0.0003], y: [2300, 12500], xt: [10000, 1000, 100, 10, 1, 0.1, 0.01, 0.001], yt: [4000, 6000, 8000, 10000, 12000] };
  const pw = W - m.l - m.r;
  const ph = H - m.t - m.b;
  const lx0 = Math.log10(dom.x[0]);
  const lxSpan = lx0 - Math.log10(dom.x[1]);
  const x = (v) => m.l + ((lx0 - Math.log10(v)) / lxSpan) * pw;
  const y = (t) => m.t + ((dom.y[1] - t) / (dom.y[1] - dom.y[0])) * ph;

  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": "Scatter plot of planets by starlight received and star temperature, with the habitable zone shaded. The table below lists the same planets." }, root);
  const clip = svgEl("clipPath", { id: "plot-clip" }, svgEl("defs", {}, svg));
  svgEl("rect", { x: m.l, y: m.t, width: pw, height: ph }, clip);

  // gridlines and ticks
  const grid = svgEl("g", { class: "grid" }, svg);
  for (const t of dom.xt) {
    svgEl("line", { x1: x(t), x2: x(t), y1: m.t, y2: m.t + ph }, grid);
    svgEl("text", { x: x(t), y: m.t + ph + 18, "text-anchor": "middle" }, svg).textContent = compact(t);
  }
  for (const t of dom.yt) {
    svgEl("line", { x1: m.l, x2: m.l + pw, y1: y(t), y2: y(t) }, grid);
    const label = dom.y[1] >= 10000 ? compact(t) : nf(0).format(t);
    svgEl("text", { x: m.l - 8, y: y(t) + 4, "text-anchor": "end" }, svg).textContent = label;
  }
  svgEl("line", { class: "baseline", x1: m.l, x2: m.l + pw, y1: m.t + ph, y2: m.t + ph }, svg);
  svgEl("text", { x: m.l + pw / 2, y: H - 6, "text-anchor": "middle", class: "ink2" }, svg)
    .textContent = "Starlight received (Earth = 1)  ← hotter · colder →";
  svgEl("text", { transform: `translate(14 ${m.t + ph / 2}) rotate(-90)`, "text-anchor": "middle", class: "ink2" }, svg)
    .textContent = "Star temperature (K)";

  // habitable zone bands
  const plot = svgEl("g", { "clip-path": "url(#plot-clip)" }, svg);
  const band = (inner, outer, fill) => {
    const pts = hzCurves.teff.map((t, i) => `${x(hzCurves[inner][i])},${y(t)}`)
      .concat(hzCurves.teff.map((t, i) => `${x(hzCurves[outer][i])},${y(t)}`).reverse());
    svgEl("polygon", { points: pts.join(" "), fill }, plot);
  };
  band("recent_venus", "early_mars", "var(--band-opt)");
  band("runaway_greenhouse", "maximum_greenhouse", "var(--band-con)");

  if (zoom === "hz") {
    const top = hzCurves.teff.length - 1;
    const mid = Math.sqrt(hzCurves.runaway_greenhouse[top] * hzCurves.maximum_greenhouse[top]);
    svgEl("text", { x: x(mid), y: m.t - 10, "text-anchor": "middle", class: "ink" }, svg).textContent = "Habitable zone";
    svgEl("text", { x: m.l + 6, y: m.t - 10, class: "ink2" }, svg).textContent = "Too hot";
    svgEl("text", { x: m.l + pw - 6, y: m.t - 10, "text-anchor": "end", class: "ink2" }, svg).textContent = "Too cold";
    if (m.r > 16) {
      svgEl("text", { x: m.l + pw + 8, y: y(3150) + 4 }, svg).textContent = "Red dwarfs";
      svgEl("text", { x: m.l + pw + 8, y: y(SUN_TEFF) + 4 }, svg).textContent = "Sun-like stars";
    }
  }

  // planets: giants first so small worlds draw on top
  const visible = planets.filter((p) => p.insol > 0 && p.st_teff && sizeGroup(p) >= 0
    && p.insol <= dom.x[0] && p.insol >= dom.x[1] && p.st_teff >= dom.y[0] && p.st_teff <= dom.y[1]);
  visible.sort((a, b) => sizeGroup(b) - sizeGroup(a));
  const r = zoom === "hz" ? 4.5 : 3;
  const dots = svgEl("g", {}, plot);
  const placed = visible.map((p) => {
    const cx = x(p.insol);
    const cy = y(p.st_teff);
    const c = svgEl("circle", { cx, cy, r, class: "pt" }, dots);
    c.style.fill = SIZE_GROUPS[sizeGroup(p)].color;
    return { p, cx, cy, c };
  });

  // Solar System reference rings
  for (const s of SOLAR_SYSTEM) {
    if (s.insol > dom.x[0] || s.insol < dom.x[1]) continue;
    const g = svgEl("g", {}, svg);
    svgEl("circle", { cx: x(s.insol), cy: y(SUN_TEFF), r: 6, fill: "none", stroke: "var(--surface-1)", "stroke-width": 5 }, g);
    svgEl("circle", { cx: x(s.insol), cy: y(SUN_TEFF), r: 6, fill: "none", stroke: "var(--text-primary)", "stroke-width": 2 }, g);
    if (zoom === "hz" || s.name === "Earth") {
      svgEl("text", { x: x(s.insol), y: y(SUN_TEFF) - 12, "text-anchor": "middle", class: "ink" }, g).textContent = s.name;
    }
  }

  // nearest-point hover, so readers don't have to land exactly on a dot
  let active = null;
  const nearest = (event) => {
    const rect = svg.getBoundingClientRect();
    const scale = W / rect.width;
    const px = (event.clientX - rect.left) * scale;
    const py = (event.clientY - rect.top) * scale;
    let best = null;
    let bestD = (24 * scale) ** 2;
    for (const d of placed) {
      const dd = (d.cx - px) ** 2 + (d.cy - py) ** 2;
      if (dd < bestD) { bestD = dd; best = d; }
    }
    return best;
  };
  svg.addEventListener("pointermove", (event) => {
    const hit = nearest(event);
    if (active && active !== hit) active.c.classList.remove("active");
    active = hit;
    if (!hit) { hideTooltip(); svg.style.cursor = "default"; return; }
    hit.c.classList.add("active");
    hit.c.parentNode.appendChild(hit.c);
    svg.style.cursor = "pointer";
    const p = hit.p;
    showTooltip(event, p.name, [
      { label: "Size (Earth = 1)", value: fmt(p.radius) },
      { label: "Starlight (Earth = 1)", value: fmt(p.insol) },
      { label: "Habitable zone", value: p.zone },
      { label: "Earth similarity", value: fmt(p.esi) },
    ]);
  });
  svg.addEventListener("pointerleave", () => { hideTooltip(); if (active) active.c.classList.remove("active"); });
  svg.addEventListener("click", (event) => { const hit = nearest(event); if (hit) openProfile(hit.p); });
}

// ---------- discoveries chart ----------
function discoveryCounts() {
  const years = planets.map((p) => p.year).filter(Boolean);
  const last = Math.max(...years);
  const rows = [];
  for (let yr = 1995; yr <= last; yr++) rows.push({ year: yr, Transit: 0, "Radial Velocity": 0, Other: 0 });
  for (const p of planets) {
    if (!p.year || p.year < 1995) continue;
    const key = p.method === "Transit" || p.method === "Radial Velocity" ? p.method : "Other";
    rows[p.year - 1995][key] += 1;
  }
  rows.forEach((r) => { r.total = r.Transit + r["Radial Velocity"] + r.Other; });
  return rows;
}

function roundedTop(xl, yTop, w, h, radius) {
  const r = Math.min(radius, h, w / 2);
  return `M${xl},${yTop + h} V${yTop + r} Q${xl},${yTop} ${xl + r},${yTop} H${xl + w - r} Q${xl + w},${yTop} ${xl + w},${yTop + r} V${yTop + h} Z`;
}

function renderDiscoveries() {
  const rows = discoveryCounts();
  const root = $("disc-chart");
  root.replaceChildren();
  const W = Math.max(320, root.clientWidth);
  const H = 300;
  const m = { l: 48, r: 8, t: 24, b: 28 };
  const pw = W - m.l - m.r;
  const ph = H - m.t - m.b;
  const maxTotal = Math.max(...rows.map((r) => r.total));
  const step = maxTotal > 1000 ? 500 : 200;
  const yMax = Math.ceil(maxTotal / step) * step;
  const y = (v) => m.t + ph - (v / yMax) * ph;
  const bandW = pw / rows.length;
  const barW = Math.min(24, bandW - 2);

  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": "Stacked columns of planets discovered per year by method. A table version follows." }, root);
  const grid = svgEl("g", { class: "grid" }, svg);
  for (let v = 0; v <= yMax; v += step) {
    if (v > 0) svgEl("line", { x1: m.l, x2: m.l + pw, y1: y(v), y2: y(v) }, grid);
    svgEl("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }, svg).textContent = nf(0).format(v);
  }
  svgEl("line", { class: "baseline", x1: m.l, x2: m.l + pw, y1: y(0), y2: y(0) }, svg);

  const peak = rows.reduce((a, b) => (b.total > a.total ? b : a));
  rows.forEach((row, i) => {
    const cx = m.l + bandW * i + bandW / 2;
    const xl = cx - barW / 2;
    if (row.year % 5 === 0) svgEl("text", { x: cx, y: H - 8, "text-anchor": "middle" }, svg).textContent = row.year;
    let cum = 0;
    const present = METHODS.filter((meth) => row[meth.key] > 0);
    present.forEach((meth, k) => {
      const v = row[meth.key];
      const yTop = y(cum + v);
      let h = y(cum) - yTop - (cum > 0 ? 2 : 0); // 2px surface gap between stacked segments
      cum += v;
      if (h <= 0) h = 0.5;
      const isTop = k === present.length - 1;
      const path = svgEl("path", { d: isTop ? roundedTop(xl, yTop, barW, h, 4) : `M${xl},${yTop}h${barW}v${h}h${-barW}Z`, class: "seg" }, svg);
      path.style.fill = meth.color;
    });
    if (row === peak) {
      svgEl("text", { x: cx, y: y(row.total) - 8, "text-anchor": "middle", class: "ink" }, svg)
        .textContent = `${row.year}: ${nf(0).format(row.total)}`;
    }
    // whole column is the hit target, bigger than the marks
    const hit = svgEl("rect", { x: m.l + bandW * i, y: m.t, width: bandW, height: ph, fill: "transparent", tabindex: 0,
      "aria-label": `${row.year}: ${row.total} planets` }, svg);
    const tip = (event) => showTooltip(event, String(row.year), [
      ...METHODS.map((meth) => ({ label: meth.label, value: nf(0).format(row[meth.key]), color: meth.color })),
      { label: "Total", value: nf(0).format(row.total) },
    ]);
    hit.addEventListener("pointermove", tip);
    hit.addEventListener("pointerleave", hideTooltip);
    hit.addEventListener("focus", () => {
      const b = hit.getBoundingClientRect();
      tip({ clientX: b.left + b.width / 2, clientY: b.top + b.height / 3 });
    });
    hit.addEventListener("blur", hideTooltip);
  });

  const table = $("disc-table");
  table.replaceChildren();
  const head = htmlEl("tr", {}, htmlEl("thead", {}, table));
  for (const h of ["Year", ...METHODS.map((meth) => meth.label), "Total"]) htmlEl("th", { textContent: h }, head);
  const body = htmlEl("tbody", {}, table);
  for (const row of rows) {
    const tr = htmlEl("tr", {}, body);
    for (const v of [row.year, ...METHODS.map((meth) => row[meth.key]), row.total]) htmlEl("td", { textContent: String(v) }, tr);
  }
}

// ---------- table ----------
const COLUMNS = [
  { key: "name", label: "Planet", text: true },
  { key: "dist_ly", label: "Light-years", digits: 1 },
  { key: "radius", label: "Size (Earth = 1)", digits: 2 },
  { key: "insol", label: "Starlight (Earth = 1)", digits: 2 },
  { key: "teq", label: "Temp. (K)", digits: 0 },
  { key: "zone", label: "Habitable zone", text: true },
  { key: "esi", label: "Earth similarity", digits: 2 },
  { key: "tsm", label: "JWST score (TSM)", digits: 1 },
];

function renderTable() {
  const query = $("search").value.trim().toLowerCase();
  let rows = query
    ? planets.filter((p) => p.name.toLowerCase().includes(query) || (p.host || "").toLowerCase().includes(query))
    : planets.filter((p) => p.habitable);
  rows = rows.slice().sort((a, b) => {
    const va = a[sort.key];
    const vb = b[sort.key];
    if (va == null) return 1;
    if (vb == null) return -1;
    return (va < vb ? -1 : va > vb ? 1 : 0) * sort.dir;
  }).slice(0, 300);

  const table = $("table");
  table.replaceChildren();
  const head = htmlEl("tr", {}, htmlEl("thead", {}, table));
  for (const col of COLUMNS) {
    const th = htmlEl("th", { textContent: col.label, tabIndex: 0 }, head);
    if (col.key === sort.key) th.setAttribute("aria-sort", sort.dir > 0 ? "ascending" : "descending");
    const resort = () => {
      sort = { key: col.key, dir: sort.key === col.key ? -sort.dir : col.text ? 1 : -1 };
      renderTable();
    };
    th.addEventListener("click", resort);
    th.addEventListener("keydown", (e) => { if (e.key === "Enter") resort(); });
  }
  const body = htmlEl("tbody", {}, table);
  for (const p of rows) {
    const tr = htmlEl("tr", { tabIndex: 0 }, body);
    for (const col of COLUMNS) {
      const td = htmlEl("td", {}, tr);
      if (col.key === "name") {
        const g = sizeGroup(p);
        const dot = htmlEl("span", { className: "dot" }, td);
        dot.style.background = g >= 0 ? SIZE_GROUPS[g].color : "var(--text-muted)";
        td.appendChild(document.createTextNode(p.name));
      } else {
        td.textContent = col.text ? (p[col.key] ?? "–") : fmt(p[col.key], col.digits);
      }
    }
    tr.addEventListener("click", () => openProfile(p));
    tr.addEventListener("keydown", (e) => { if (e.key === "Enter") openProfile(p); });
  }
  if (!rows.length) htmlEl("td", { textContent: "No matching planets.", colSpan: COLUMNS.length }, htmlEl("tr", {}, body));
}

// ---------- planet profile ----------
function lifeNotes(p) {
  const notes = [];
  const sun = `${fmt(p.insol)}× the sunlight Earth gets`;
  if (p.zone === "conservative") {
    notes.push(`Receives ${sun}, inside the conservative habitable zone: even cautious climate models allow oceans here.`);
  } else if (p.zone === "optimistic") {
    notes.push(`Receives ${sun}, inside the optimistic habitable zone: liquid water is possible if it behaves like early Venus or early Mars once did.`);
  } else if (p.zone === "too hot") {
    notes.push(`Receives ${sun}: too much for surface water. Any oceans would boil away, as probably happened on Venus.`);
  } else if (p.zone === "too cold") {
    notes.push(`Receives ${sun}: surface water would freeze, though oceans could hide under ice, like on Jupiter's moon Europa.`);
  }

  if (p.size === "rocky") {
    notes.push("Small enough that it is probably rocky, like Earth.");
  } else if (p.size === "sub-Neptune") {
    notes.push("Between Earth and Neptune in size. It could be a rocky super-Earth, a deep-ocean water world, or a mini-Neptune wrapped in thick gas. Few planets fall near 1.8× Earth's radius (the \"radius gap\"), which hints the two kinds form differently.");
  } else if (p.size) {
    notes.push("A gas or ice giant with no solid surface. If it has large moons in the habitable zone, those could be worth a look.");
  }

  if (p.st_teff && p.st_teff < 4000 && p.zone !== "too cold") {
    notes.push("Orbits a red dwarf: a small, cool star. Planets this close are probably tidally locked, with one side always facing the star, and young red dwarfs flare hard enough to strip atmospheres. JWST found that TRAPPIST-1 b and c likely have no thick atmosphere.");
  }

  if (p.tsm != null) {
    notes.push(p.jwst
      ? `Passes in front of its star and scores ${fmt(p.tsm, 1)} on the Transmission Spectroscopy Metric, enough for JWST to look for gases like water, carbon dioxide and methane in its atmosphere.`
      : `Passes in front of its star, but its Transmission Spectroscopy Metric of ${fmt(p.tsm, 1)} is below the follow-up bar (10 for rocky worlds, 90 for bigger ones), so its atmosphere is hard to study with today's telescopes.`);
  } else {
    notes.push("Does not pass in front of its star from our viewpoint, so we can't study its atmosphere by watching starlight filter through it. The planned Habitable Worlds Observatory aims to photograph planets like this directly.");
  }
  if (p.mass_est) notes.push("Its mass has not been measured; the value shown is a typical mass for its size.");
  return notes;
}

function openProfile(p) {
  const card = $("profile-card");
  const root = $("profile");
  root.replaceChildren();
  const head = htmlEl("div", { className: "profile-head" }, root);
  const titles = htmlEl("div", {}, head);
  htmlEl("h2", { textContent: p.name }, titles);
  htmlEl("p", { className: "muted", textContent: `Discovered ${p.year ?? "?"} by ${p.method ?? "unknown method"}${p.facility ? ` (${p.facility})` : ""}` }, titles);
  const close = htmlEl("button", { className: "ghost", type: "button", textContent: "Close" }, head);
  close.addEventListener("click", () => { card.hidden = true; });

  const facts = htmlEl("div", { className: "facts" }, root);
  const fact = (k, v) => {
    const d = htmlEl("div", {}, facts);
    htmlEl("span", { className: "k", textContent: k }, d);
    htmlEl("span", { className: "v", textContent: v }, d);
  };
  fact("Distance", p.dist_ly != null ? `${fmt(p.dist_ly, 1)} light-years` : "–");
  fact("Star", `${p.st_type ? `${p.st_type}, ` : ""}${p.st_teff ? `${nf(0).format(p.st_teff)} K` : "–"}`);
  fact("Year length", p.period_d != null ? `${fmt(p.period_d, p.period_d < 10 ? 2 : 0)} days` : "–");
  fact("Size", p.radius != null ? `${fmt(p.radius)}× Earth` : "–");
  fact("Mass", p.mass != null ? `${fmt(p.mass)}× Earth${p.mass_est ? " (est.)" : ""}` : "–");
  fact("Temperature", p.teq != null ? `${nf(0).format(p.teq)} K (Earth: 255 K)` : "–");
  fact("Earth similarity", p.esi != null ? `${fmt(p.esi)} of 1.00` : "–");
  fact("JWST score (TSM)", p.tsm != null ? fmt(p.tsm, 1) : "n/a");

  const ul = htmlEl("ul", { className: "notes" }, root);
  for (const n of lifeNotes(p)) htmlEl("li", { textContent: n }, ul);
  htmlEl("p", { className: "muted", textContent: "Temperatures assume no greenhouse effect; Earth's real average is 288 K." }, root);

  card.hidden = false;
  card.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// ---------- wiring ----------
function setupTheme() {
  const btn = $("theme");
  const current = () => document.documentElement.dataset.theme
    || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  const label = () => { btn.textContent = current() === "dark" ? "Light mode" : "Dark mode"; };
  btn.addEventListener("click", () => {
    document.documentElement.dataset.theme = current() === "dark" ? "light" : "dark";
    label();
  });
  label();
}

function setupZoom() {
  for (const btn of document.querySelectorAll("[data-zoom]")) {
    btn.addEventListener("click", () => {
      zoom = btn.dataset.zoom;
      document.querySelectorAll("[data-zoom]").forEach((b) => b.classList.toggle("on", b === btn));
      renderHZ();
    });
  }
}

async function main() {
  setupTheme();
  setupZoom();
  const data = await (await fetch("data/planets.json")).json();
  const keys = Object.keys(data.columns);
  planets = data.columns.name.map((_, i) => Object.fromEntries(keys.map((k) => [k, data.columns[k][i]])));
  hzCurves = data.hz;
  $("generated").textContent = `Last updated ${data.generated.slice(0, 10)}.`;

  renderLegend($("hz-legend"), [
    ...SIZE_GROUPS.map((g) => ({ label: g.label, color: g.color })),
    { label: "Solar System", className: "ring" },
    { label: "Conservative zone", className: "band", bg: "var(--band-con)" },
    { label: "Optimistic zone", className: "band", bg: "var(--band-opt)" },
  ]);
  renderLegend($("disc-legend"), METHODS.map((meth) => ({ label: meth.label, color: meth.color })), "rect");
  renderTiles();
  renderHZ();
  renderDiscoveries();
  renderTable();
  $("search").addEventListener("input", renderTable);

  let pending;
  new ResizeObserver(() => {
    clearTimeout(pending);
    pending = setTimeout(() => { renderHZ(); renderDiscoveries(); }, 120);
  }).observe($("hz-chart"));
}

main().catch((err) => {
  console.error(err);
  $("hz-chart").textContent = "Could not load data/planets.json. Run `uv run exolife export` first.";
});
