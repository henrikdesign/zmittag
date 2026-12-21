// Zmittag – Logik der Tagesseite (wird beim Bauen in index.html eingesetzt).
// Die Tagesdaten liegen in window.ZMITTAG; alles läuft in einem Block, damit nichts global wird.
{
const Z = window.ZMITTAG || {day:{places:[]}, map:{}};
const D = Z.day, M = Z.map || {};
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const NS = "http://www.w3.org/2000/svg";
const WCOL = [["#e30003", "#fff"], ["#64dbe4", "#000"], ["#7100cb", "#fff"], ["#e4de00", "#000"], ["#e400e4", "#fff"], ["#d0c597", "#000"], ["#bc00d7", "#fff"], ["#e48420", "#000"]];   // Farben der animierten Nose-Marke (nose.ch)   // Farben der animierten Nose-Marke (nose.ch)
const places = D.places || [];
// Datum: lang («Montag, 21. Dezember»), auf dem Handy kurz («Mo, 21. Dezember»)
{ const L = D.dateLabel || "", S = L.replace(/^(\S{2})\S*,/, "$1,");
  $("day").innerHTML = `<span class="dl">${esc(L)}</span><span class="ds">${esc(S)}</span>`; }
$("credit").textContent = M.credit || "";

// ---------- Wetter
// Wettersymbole, Variante A: gefüllte weisse Flächen wie die Zeichen in den Kartenplättchen; Niederschlag grau
const ICONS = {
  sun: '<circle cx="26" cy="26" r="9" fill="#fff"/><g stroke="#fff" stroke-width="3" stroke-linecap="round"><path d="M26 7v4M26 41v4M7 26h4M41 26h4M12.6 12.6l2.8 2.8M36.6 36.6l2.8 2.8M39.4 12.6l-2.8 2.8M15.4 36.6l-2.8 2.8"/></g>',
  partly: '<circle cx="19" cy="18" r="7" fill="#fff"/><path d="M15 40h22a8 8 0 0 0-1-16 10 10 0 0 0-19 3 6.5 6.5 0 0 0-2 13z" fill="#fff" stroke="#000" stroke-width="2.5"/>',
  cloud: '<path d="M13 38h26a9 9 0 0 0-1-18 12 12 0 0 0-23 4 7 7 0 0 0-2 14z" fill="#fff"/>',
  fog: '<path d="M13 30h26a9 9 0 0 0-1-18 12 12 0 0 0-23 4 7 7 0 0 0-2 14z" fill="#fff"/><path d="M10 37h32M14 43h24" stroke="#b4b4b4" stroke-width="3" stroke-linecap="round"/>',
  rain: '<path d="M13 30h26a9 9 0 0 0-1-18 12 12 0 0 0-23 4 7 7 0 0 0-2 14z" fill="#fff"/><path d="M18 35l-3 7M27 35l-3 7M36 35l-3 7" stroke="#b4b4b4" stroke-width="3" stroke-linecap="round"/>',
  snow: '<path d="M13 30h26a9 9 0 0 0-1-18 12 12 0 0 0-23 4 7 7 0 0 0-2 14z" fill="#fff"/><g fill="#b4b4b4"><circle cx="17" cy="38" r="2.5"/><circle cx="26" cy="42" r="2.5"/><circle cx="35" cy="38" r="2.5"/></g>',
  storm: '<path d="M13 30h26a9 9 0 0 0-1-18 12 12 0 0 0-23 4 7 7 0 0 0-2 14z" fill="#fff"/><path d="M27 32l-6 9h6l-4 8" fill="none" stroke="#b4b4b4" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>',
};
// ---------- Wetter: aktuelles Wetter direkt von Open-Meteo (alle 10 Minuten neu).
// Bis die Antwort da ist (oder wenn sie ausbleibt), steht die Prognose für 11–14 Uhr aus dem Morgenlauf da.
ICONS.moon = '<path d="M31 12a14 14 0 1 0 9 22 11 11 0 0 1-9-22z" fill="#fff"/>';
const W = D.weather;
function wxShow(icon, text, temp, title) {
  $("wx").innerHTML = `<svg viewBox="0 0 52 52" role="img" aria-label="${esc(text)}">${ICONS[icon] || ICONS.cloud}</svg>
    <span><b>${esc(temp)}°</b><i class="wt"> ${esc(text)}</i></span>`;
  $("wx").title = title + " Klick: ganzer Wetterbericht bei MeteoSchweiz";
}
function wxClassify(code, day) {
  if (code <= 1) return day ? ["sun", "sonnig"] : ["moon", "klar"];
  if (code === 2) return day ? ["partly", "teils bewölkt"] : ["moon", "teils bewölkt"];
  if (code === 3) return ["cloud", "bedeckt"];
  if (code === 45 || code === 48) return ["fog", "Nebel"];
  if ((code >= 71 && code <= 77) || code === 85 || code === 86) return ["snow", "Schnee"];
  if (code >= 95) return ["storm", "Gewitter"];
  if ((code >= 51 && code <= 67) || (code >= 80 && code <= 82)) return ["rain", "Regen"];
  return ["cloud", "bewölkt"];
}
if (W) {
  wxShow(W.icon, W.text, W.tmin === W.tmax ? W.tmax : W.tmin + "–" + W.tmax, `Prognose über Mittag (11–14 Uhr): ${W.text}, ${W.tmin}–${W.tmax} °C.`);
  // Regenhinweis betrifft den Mittag: nach 14 Uhr nicht mehr zeigen
  if (W.warn && (D.preview || (() => { const f = new Intl.DateTimeFormat("sv-SE", {timeZone: "Europe/Zurich", dateStyle: "short", timeStyle: "short"}).format(new Date());
      return f.slice(0, 10) === D.date && f.slice(11, 16) < "14:00"; })())) {
    const w = $("warn"); w.classList.add("on"); w.innerHTML = `<b>${W.icon === "snow" ? "Schnee" : "Regen"}</b><span>${esc(W.warn)}</span>`; }
} else {
  $("wx").innerHTML = `<span>Wetterbericht</span>`;   // ohne Prognose trotzdem der Weg zu MeteoSchweiz
}
const WX_URL = "https://api.open-meteo.com/v1/forecast?latitude=47.3933&longitude=8.5110"
  + "&current=temperature_2m,weather_code,is_day&timezone=Europe%2FZurich";
async function wxNow() {
  if (D.preview || document.hidden) return;
  try {
    const r = await fetch(WX_URL, {cache: "no-store"}); if (!r.ok) return;
    const c = (await r.json()).current; if (!c || c.temperature_2m == null) return;
    const [icon, text] = wxClassify(c.weather_code ?? 3, c.is_day !== 0);
    wxShow(icon, text, Math.round(c.temperature_2m), `Aktuell in Zürich-West (${(c.time || "").slice(11, 16)} Uhr): ${text}, ${Math.round(c.temperature_2m)} °C.`);
  } catch (e) { /* offline: Prognose bleibt stehen */ }
}
wxNow(); setInterval(wxNow, 10 * 60 * 1000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) wxNow(); });

// ---------- Karte zeichnen (Meter relativ zu Nose, y nach Süden)
const lat0 = D.office?.lat ?? 47.3933464, lng0 = D.office?.lng ?? 8.5110497;
const kx = 111320 * Math.cos(lat0 * Math.PI / 180), ky = 111320;
const P = (lat, lng) => [(lng - lng0) * kx, -(lat - lat0) * ky];
const svg = $("map");
const el = (tag, attrs, parent) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); (parent || svg).appendChild(e); return e; };
el("rect", {x:-5000, y:-5000, width:10000, height:10000, fill:"#050505"});
const gMap = el("g", {}), gLab = el("g", {}), gPins = el("g", {});
const STYLE = {p:["#0b140b",0,1], w:["#0b1822",0,1], R:["#0e202d",34,0], m:["#222",4,0], r:["#333",2,0], M:["#3c3c3c",7,0]};
const ways = (M.enc || "").split("\n").filter(Boolean).map(line => {
  const [k, n, s] = line.split("|"); let x = 0, y = 0;
  const pts = s.split(";").map(t => { const [dx, dy] = t.split(",").map(Number); x += dx; y += dy; return [x, y]; });
  return {k, n, pts};
});
const order = "pwRmrM";
ways.sort((a, b) => order.indexOf(a.k) - order.indexOf(b.k));
for (const w of ways) {
  const st = STYLE[w.k]; if (!st) continue;
  const pts = w.pts.map(p => p.join(",")).join(" ");
  if (st[2]) el("polygon", {points:pts, fill:st[0]}, gMap);
  else { const e = el("polyline", {points:pts, fill:"none", stroke:st[0], "stroke-width":st[1], "stroke-linecap":"round", "stroke-linejoin":"round"}, gMap);
    if (w.k === "r") e.setAttribute("stroke-dasharray", "8 6"); }
}
// Strassennamen: längstes Teilstück je Name
const best = {};
for (const w of ways) if (w.n && (w.k === "M" || w.k === "m")) {
  let L = 0; for (let i = 1; i < w.pts.length; i++) L += Math.hypot(w.pts[i][0]-w.pts[i-1][0], w.pts[i][1]-w.pts[i-1][1]);
  if (!best[w.n] || L > best[w.n].L) best[w.n] = {L, pts: w.pts.slice()};
}
let li = 0;
for (const [name, b] of Object.entries(best)) {
  if (b.L < 180 || name.length * 7 > b.L) continue;
  if (b.pts[0][0] > b.pts[b.pts.length-1][0]) b.pts.reverse();
  const id = "st" + (li++);
  el("path", {id, d:"M" + b.pts.map(p => p.join(",")).join("L"), fill:"none"}, gLab);
  const t = el("text", {class:"street"}, gLab);
  const tp = el("textPath", {href:"#" + id, startOffset:"50%", "text-anchor":"middle", "dominant-baseline":"middle"}, t);
  tp.textContent = name;
}
// Büro
const off = el("g", {class:"office"}, gPins);
// Nose: roter Kreis mit dem «n» aus der Wortmarke von nose.ch
const offR = el("circle", {r:1, fill:"#e10e15"}, off);
const offT = el("path", {d: "M0,6.8h4.8v2.6h0c1.3-2.1,3.5-3,5.6-3,5.4,0,6.8,3,6.8,7.6v11.4h-5v-10.5c0-3-.8-4.6-3.3-4.6s-4,1.5-4,5.3v9.6H0V6.8Z", fill:"#fff"}, off);

// Pins (sehr nahe Punkte leicht auseinanderziehen)
for (const p of places) { [p._x, p._y] = P(p.lat, p.lng); }
// Foodtrucks stehen am selben Ort: als Stapel untereinander zeigen, Abstand in Bildschirm-Pixeln (siehe apply)
const truckStack = places.filter(p => p.kind === "trucks");
// nach oben gestapelt, weg von Molki und Tonino, leicht schräg parallel zur Strasse daneben (ca. 25° aus der Senkrechten)
truckStack.forEach((p, i) => { const k = truckStack.length - 1 - i; p._ax = p._x; p._ay = p._y; p._dx = k * 22 * 0.42; p._dy = -k * 22 * 0.91; });
for (let i = 0; i < places.length; i++) for (let j = i + 1; j < places.length; j++) {
  const a = places[i], b = places[j], d = Math.hypot(a._x - b._x, a._y - b._y);
  if (a.kind === "trucks" && b.kind === "trucks") continue;
  if (d < 20) { const ang = d ? Math.atan2(b._y - a._y, b._x - a._x) : j; const push = (20 - d) / 2;
    a._x -= Math.cos(ang) * push; a._y -= Math.sin(ang) * push; b._x += Math.cos(ang) * push; b._y += Math.sin(ang) * push; }
}
// Kein Pin unter dem Nose-Kreis: zu nahe Pins (z. B. Salotto im selben Haus) strahlenförmig nach aussen schieben,
// in ihrer eigenen Richtung; liegen mehrere fast auf Nose, werden sie im Kreis verteilt
{ const R = 36, near = places.filter(p => p.kind !== "trucks" && Math.hypot(p._x, p._y) < R);
  near.forEach((p, i) => { const d = Math.hypot(p._x, p._y);
    const ang = d > 4 ? Math.atan2(p._y, p._x) : -Math.PI / 2 + i * 2 * Math.PI / near.length;
    p._x = Math.cos(ang) * R; p._y = Math.sin(ang) * R; }); }
// Zeichen der Kategorien (Variante H): Schale = Tagesmenü, Besteck = feste Karte, Wagen = Foodtruck
const DEFS = el("defs", {});
DEFS.innerHTML = `<symbol id="gl-daily" viewBox="-10 -10 20 20" overflow="visible"><path d="M-6 .6h12c0 3.5-2.7 5.4-6 5.4s-6-1.9-6-5.4z" fill="currentColor"/><path d="M-2.6-1.2c-1.2-1.3 1.2-2.4 0-3.9M.4-1.2c-1.2-1.3 1.2-2.4 0-3.9M3.4-1.2c-1.2-1.3 1.2-2.4 0-3.9" fill="none" stroke="currentColor" stroke-width="1.1" stroke-linecap="round"/></symbol>
<symbol id="gl-fixed" viewBox="-10 -10 20 20" overflow="visible"><path d="M-2.6-5.6v4.4M-4-5.6v3.2c0 1 .6 1.6 1.4 1.6s1.4-.6 1.4-1.6v-3.2M-2.6-.8v6.4" fill="none" stroke="currentColor" stroke-width="1.1" stroke-linecap="round"/><path d="M2.2 5.6V-5.6c1.9.8 2.7 2.8 2.5 5.4l-1.2.6v5.2z" fill="currentColor"/></symbol>
<symbol id="gl-trucks" viewBox="-10 -10 20 20" overflow="visible"><path d="M-6.4-3.2h7.6v5.6h-7.6zM1.8-1.2h2.6l2 2.3v1.3h-4.6z" fill="currentColor"/><circle cx="-3.6" cy="3" r="1.7" fill="currentColor" stroke="var(--bgc,#fff)" stroke-width=".9"/><circle cx="3.6" cy="3" r="1.7" fill="currentColor" stroke="var(--bgc,#fff)" stroke-width=".9"/></symbol>`;
const BADGE = {daily: ["#ffffff", "#000000"], fixed: ["#3a3a3a", "#ffffff"], trucks: ["#ffffff", "#000000"]};
const badgeSVG = k => { const [bg, ink] = BADGE[k] || BADGE.fixed; return `<svg class="mk" viewBox="-10 -10 20 20" aria-hidden="true"><circle r="10" fill="${bg}"/><use href="#gl-${k}" x="-10" y="-10" width="20" height="20" style="color:${ink};--bgc:${bg}"/></svg>`; };
const pinEls = {};
for (const p of places) {
  const g = el("g", {class:"pin", tabindex:"0", role:"button", "aria-label":p.name}, gPins);
  g.dataset.kind = p.kind;
  const trucks = p.kind === "trucks";
  // unsichtbarer Kreis: Lage, Klickfläche und Platzbedarf für die Beschriftungen; sichtbar ist das Plättchen darüber
  el("circle", {class:"dot", cx:p._x, cy:p._y, fill:"transparent", stroke:"none"}, g).dataset.base = 9;
  const [bg, ink] = BADGE[p.kind] || BADGE.fixed;
  const bd = el("g", {class:"bd"}, g), sc = el("g", {class:"sc"}, bd);
  el("circle", {r:10, fill:bg}, sc);
  const u = el("use", {href:"#gl-" + p.kind, x:-10, y:-10, width:20, height:20}, sc); u.style.color = ink; u.style.setProperty("--bgc", bg);
  const t = el("text", {}, g); t.textContent = p.short;
  g.addEventListener("click", e => { e.stopPropagation(); open(p.id); });
  g.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(p.id); } });
  pinEls[p.id] = g;
}
off.parentNode.appendChild(off);   // Nose-Markierung immer zuoberst
// Legende: steht bei den Gruppenköpfen der Liste (siehe renderList)

// ---------- Ansicht: Start auf Nose zentriert, verschieben, zoomen
let vb;
const scale = () => { const r = svg.getBoundingClientRect(); return Math.max(vb.w / (r.width || 1), vb.h / (r.height || 1)); };
function home() {
  // Nose in der Mitte; Massstab so, dass das Toni-Areal (Molki, Tonino, Topolino) noch im Bild ist
  const r = svg.getBoundingClientRect(), asp = (r.height || 400) / (r.width || 600);
  const near = places.filter(p => p.kind !== "fixed").map(p => Math.hypot(p._x, p._y)).sort((a, b) => a - b);
  const reach = (near[Math.min(2, near.length - 1)] || 400) * 1.35;
  // etwas Luft für den weich auslaufenden Rand
  const w = Math.max(reach * 2, reach * 2 / asp, 700) * 1.1;
  // Nose leicht über der Mitte: die meisten Lokale liegen südlich, so bleibt unten Luft vor dem Verlauf
  vb = {x: -w / 2, y: -w * asp * .42, w, h: w * asp}; apply();
}
// Beschriftungen: nahe Lokale zuerst; was sich mit einer schon gesetzten Beschriftung überschneidet, wird ausgeblendet
let labelOrder = null;
function declutter(s) {
  if (!labelOrder) labelOrder = [...places].sort((a, b) => (b.kind === "trucks") - (a.kind === "trucks") || a.walk - b.walk).map(p => pinEls[p.id]);
  const order = [...labelOrder].sort((a, b) => b.classList.contains("sel") - a.classList.contains("sel"));
  const placed = [], pad = 2 * s;
  try { placed.push(off.getBBox()); } catch (e) {}
  // Punkte der anderen Pins gelten auch als belegt
  // (ausgeblendete Pins, z. B. heute geschlossene, zählen nicht)
  const dots = order.filter(g => getComputedStyle(g).display !== "none").map(g => { const c = g.querySelector(".dot"), r = +c.getAttribute("r"); return {g, x: +c.getAttribute("cx") - r, y: +c.getAttribute("cy") - r, width: 2 * r, height: 2 * r}; });
  for (const g of order) {
    const t = g.querySelector("text"); let b;
    try { b = t.getBBox(); } catch (e) { continue; }
    if (!b.width) continue;
    const hit = [...placed, ...dots.filter(d => d.g !== g)].some(o => b.x < o.x + o.width + pad && o.x < b.x + b.width + pad && b.y < o.y + o.height + pad && o.y < b.y + b.height + pad);
    if (hit && !g.classList.contains("sel")) t.style.display = "none"; else placed.push(b);
  }
}
function apply() {
  svg.setAttribute("viewBox", `${vb.x} ${vb.y} ${vb.w} ${vb.h}`);
  const s = scale();
  svg.style.setProperty("--s", s);   // für die Hover-Grösse der Foodtruck-Ringe
  for (const p of truckStack) { p._x = p._ax + p._dx * s; p._y = p._ay + p._dy * s;
    const c = pinEls[p.id].querySelector(".dot"); c.setAttribute("cx", p._x); c.setAttribute("cy", p._y); }
  for (const g of Object.values(pinEls)) {
    const c = g.querySelector(".dot"), t = g.querySelector("text"), b = +c.dataset.base;
    c.setAttribute("r", b * s); c.setAttribute("stroke-width", 2 * s);
    g.querySelector(".bd")?.setAttribute("transform", `translate(${c.getAttribute("cx")} ${c.getAttribute("cy")}) scale(${.9 * s})`);
    t.setAttribute("x", +c.getAttribute("cx") + 15 * s); t.setAttribute("y", +c.getAttribute("cy") + 4 * s);
    t.style.fontSize = 12.5 * s + "px";
    t.style.display = "";
  }
  offR.setAttribute("transform", `scale(${13 * s})`);
  // «n» 11 px hoch, optisch zentriert: waagrecht nach dem Flächenschwerpunkt (x 8.48 – der volle linke Stamm
  // wiegt mehr als die Schulter rechts), senkrecht nach der Mitte der Umrandung (y 15.9), dann ~0.4 px angehoben,
  // weil genau mittig Gesetztes tiefer wirkt (wie der Querstrich im H)
  const ls = 11 * s / 18.8;
  offT.setAttribute("transform", `scale(${ls}) translate(-8.48 ${-(15.9 + 0.4 * s / ls).toFixed(3)})`);
  gLab.querySelectorAll("text").forEach(t => { t.style.fontSize = 11 * s + "px"; t.style.display = s > 1.6 ? "none" : ""; });
  declutter(s);
  placePop();
}
function zoom(f, cx, cy) {
  const nw = Math.min(Math.max(vb.w * f, 300), 4200), k = nw / vb.w;
  if (cx === undefined) { cx = vb.x + vb.w / 2; cy = vb.y + vb.h / 2; }
  vb = {x: cx - (cx - vb.x) * k, y: cy - (cy - vb.y) * k, w: vb.w * k, h: vb.h * k}; apply();
}
const toMap = (X, Y) => { const r = svg.getBoundingClientRect(), s = scale();
  return [vb.x - (r.width * s - vb.w) / 2 + (X - r.left) * s, vb.y - (r.height * s - vb.h) / 2 + (Y - r.top) * s]; };
const toScreen = (x, y) => { const r = svg.getBoundingClientRect(), s = scale();
  return [(x - vb.x + (r.width * s - vb.w) / 2) / s, (y - vb.y + (r.height * s - vb.h) / 2) / s]; };
$("zin").onclick = () => zoom(.7); $("zout").onclick = () => zoom(1 / .7); $("home").onclick = () => { close(); home(); };
// Scrollen über der Karte scrollt die Seite. Zoomen mit Ctrl/⌘ + Scrollen (Trackpad-Pinch meldet sich auch so),
// auf dem Handy verschieben und zoomen mit zwei Fingern – wie bei eingebetteten Karten üblich.
const MAC = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
let gestT = 0;
const hint = text => { const g = $("gesture"); g.textContent = text; g.classList.add("on"); clearTimeout(gestT); gestT = setTimeout(() => g.classList.remove("on"), 1100); };
svg.addEventListener("wheel", e => {
  if (!e.ctrlKey && !e.metaKey) { hint(MAC ? "Zum Zoomen ⌘ + Scrollen" : "Zum Zoomen Ctrl + Scrollen"); return; }
  e.preventDefault(); const [mx, my] = toMap(e.clientX, e.clientY); zoom(e.deltaY < 0 ? .85 : 1 / .85, mx, my);
}, {passive:false});
const ptr = new Map(); let pinch = null, mid = null, moved = 0;
svg.addEventListener("pointerdown", e => { if (e.target.closest(".pin")) return; if (e.pointerType !== "touch") svg.setPointerCapture(e.pointerId); ptr.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; svg.classList.add("drag"); });
svg.addEventListener("pointermove", e => {
  if (!ptr.has(e.pointerId)) return;
  const prev = ptr.get(e.pointerId); ptr.set(e.pointerId, [e.clientX, e.clientY]);
  if (ptr.size === 1 && e.pointerType === "touch") { moved += Math.abs(e.clientX - prev[0]) + Math.abs(e.clientY - prev[1]); if (moved > 12) hint("Karte mit zwei Fingern verschieben"); return; }
  if (ptr.size === 1) { const s = scale(); vb.x -= (e.clientX - prev[0]) * s; vb.y -= (e.clientY - prev[1]) * s; moved += Math.abs(e.clientX - prev[0]) + Math.abs(e.clientY - prev[1]); apply(); }
  else if (ptr.size === 2) { const [a, b] = [...ptr.values()], d = Math.hypot(a[0]-b[0], a[1]-b[1]);
    const cx = (a[0]+b[0])/2, cy = (a[1]+b[1])/2;
    // verschieben: der Mittelpunkt der beiden Finger zieht die Karte mit
    if (mid) { const s = scale(); vb.x -= (cx - mid[0]) * s; vb.y -= (cy - mid[1]) * s; apply(); }
    if (pinch) { const [mx, my] = toMap(cx, cy); zoom(pinch / d, mx, my); } pinch = d; mid = [cx, cy]; moved = 99; }
});
const up = e => { ptr.delete(e.pointerId); if (ptr.size < 2) { pinch = null; mid = null; } if (!ptr.size) svg.classList.remove("drag"); };
svg.addEventListener("pointerup", e => { const tap = moved < 6 && ptr.size === 1; up(e); if (tap) close(); });
svg.addEventListener("pointercancel", up);
// Höhe ändert sich (z. B. Karte wächst beim Scrollen): Massstab und obere Kante behalten, nur unten mehr zeigen
new ResizeObserver(() => { if (!vb) return; const r = svg.getBoundingClientRect(); if (r.width && r.height) vb.h = vb.w * r.height / r.width; apply(); }).observe(svg);
// Nebeneinander-Ansicht: Karte reicht von ihrer Oberkante bis 16 px vor den Fensterrand
const wide = matchMedia("(min-width: 1024px)");
let mhRaf = 0;
function mapHeight() {
  mhRaf = 0;
  const w = $("mapwrap");
  if (!wide.matches) { w.style.removeProperty("--mh"); return; }
  const top = Math.max(16, w.parentElement.querySelector(".finder").getBoundingClientRect().top);
  w.style.setProperty("--mh", Math.round(innerHeight - top - 16) + "px");
}
const mhLater = () => { if (!mhRaf) mhRaf = requestAnimationFrame(mapHeight); };
addEventListener("scroll", mhLater, {passive: true}); addEventListener("resize", mhLater); wide.addEventListener?.("change", mhLater);
mapHeight();
// (Bewertung entfernt am 18.12.2026 – der Stand mit Bewertung liegt im Zweig «mit-bewertung»)


// ---------- Popup
let selected = null;
function dishHTML(d) {
  const tg = [d.vegan ? "vegan" : d.veg ? "vegi" : "", d.climate ? "klimafreundlich" : ""].filter(Boolean).join(" · ");
  const sub = [d.desc, d.incl && "inkl. " + d.incl].filter(Boolean).join(" · ");
  return `<div class="dish${d.img ? "" : " noimg"}">${d.img ? `<img src="${esc(d.img)}" alt="${esc(d.name)}" loading="lazy">` : ""}
   <div><div class="t"><b>${d.soup ? "Suppe: " : ""}${esc(d.name)}</b><span class="p">${esc(d.price)}</span></div>
   ${sub ? `<div class="d">${esc(sub)}</div>` : ""}${tg ? `<div class="tags">${tg}</div>` : ""}</div></div>`;
}
function popHTML(p) {
  // Kopf in ruhigen Zeilen: Art des Lokals, dann Zeit und Weg, dann Preise
  const dist = p.meters ? ` (${p.meters < 1000 ? p.meters + " m" : (p.meters / 1000).toFixed(1) + " km"})` : "";
  const meta = [
    p.kind === "fixed" ? `${p.group} · ${p.hint}` : (p.kind === "trucks" ? ["Foodtruck", p.hint, "vor dem Toni-Areal"].filter(Boolean).join(" · ") : ""),
    [p.hours ? "Heute " + p.hours : "", `${p.walk} Min. zu Fuss${dist}`].filter(Boolean).join(" · "),
    p.priceMin != null ? (p.priceMin === p.priceMax ? `Hauptgerichte ${p.priceMin.toFixed(2)} CHF` : `Hauptgerichte ${p.priceMin.toFixed(2)}–${p.priceMax.toFixed(2)} CHF · typisch ${p.typPrice.toFixed(2)}`) : "",
  ].filter(Boolean).map(t => `<span>${esc(t)}</span>`).join("");
  let body;
  if (p.status) body = `<p class="closed">${esc(p.status)}</p>`;
  // Foodtruck: Link zur eigenen Website des Trucks (so wie auf der Gastronomie-Seite der ZHdK verlinkt)
  else if (p.kind === "trucks" && !p.dishes.length) body = `<p class="closed">Steht heute vor dem Toni-Areal. Angebot und Menü auf der Website des Trucks.</p>`;
  else if ((p.kind === "fixed" || p.kind === "trucks") && p.dishes.length) {
    let sec = null, html = "";
    for (const d of p.dishes) { if (d.line !== sec) { sec = d.line; html += `<h3 class="sec">${esc(sec)}</h3>`; } html += dishHTML({...d, line: ""}); }
    body = `<div class="menu" tabindex="0" aria-label="Karte ${esc(p.name)}">${html}</div>`
      + `<div class="mnote">${p.menuNote ? esc(p.menuNote) + " " : ""}${esc(p.menuFrom || (p.kind === "trucks" ? "Karte von der Website des Trucks" : "Karte von der Website des Lokals"))}, Stand ${esc(p.menuAsOf.split("-").reverse().join("."))}.</div>`;
  }
  else if (p.dishes.length) body = p.dishes.map(dishHTML).join("");
  else if (p.changing) body = `<p class="closed">Wechselnde Tageskarte – steht nicht online. Am besten vor Ort schauen.</p>`;
  else body = `<p class="closed">Speisekarte noch nicht erfasst.</p>`;
  return `<button class="x" id="popX" aria-label="Schliessen"><svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true"><path d="M2 2l10 10M12 2L2 12" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg></button><h2 id="popTitle">${esc(p.name)}</h2><div class="meta">${meta}</div><div class="body" tabindex="-1">${body}
   ${p.note ? `<div class="d" style="font-size:12px;color:#888;margin:6px 0 10px">${esc(p.note)}</div>` : ""}</div>
   <div class="acts">
   ${p.route ? `<a href="${esc(p.route)}" target="_blank" rel="noopener">Fussweg ab Nose</a>` : ""}
   ${p.web ? `<a href="${esc(p.web)}" target="_blank" rel="noopener">${p.webMaps ? "Google Maps" : p.kind === "trucks" ? "Website " + esc(p.name) : "Website"}</a>` : ""}
   ${p.source && p.source !== p.web && !(p.kind === "trucks" && p.web && !p.webMaps) ? `<a href="${esc(p.source)}" target="_blank" rel="noopener">${p.kind === "fixed" ? "Speisekarte" : "Menü (Quelle)"}</a>` : ""}</div>`;
}
function refreshPop() {
  const p = places.find(x => x.id === selected); if (!p) return;
  const pop = $("pop"), b0 = pop.querySelector(".body"), y = b0 ? b0.scrollTop : 0; pop.innerHTML = popHTML(p); const b1 = pop.querySelector(".body"); if (b1) b1.scrollTop = y;
  $("popX").onclick = close;
}
function placePop() {
  const p = places.find(x => x.id === selected), pop = $("pop"); if (!p || !pop.classList.contains("on")) return;
  if (matchMedia("(max-width:700px)").matches) { pop.style.left = ""; pop.style.top = ""; return; }
  const wrap = $("mapwrap").getBoundingClientRect(), [sx, sy] = toScreen(p._x, p._y);
  const w = pop.offsetWidth, h = pop.offsetHeight;
  let left = sx + 18, top = sy - 40;
  const ctrlLeft = document.querySelector(".ctrl").getBoundingClientRect().left - wrap.left;   // nicht unter die Zoomknöpfe
  if (left + w > ctrlLeft - 8) left = sx - w - 18;
  left = Math.max(8, Math.min(left, wrap.width - w - 8)); top = Math.max(8, Math.min(top, wrap.height - h - 8));
  pop.style.left = left + "px"; pop.style.top = top + "px";
}
function open(id, center) {
  selected = id; const p = places.find(x => x.id === id); if (!p) return;
  for (const [k, g] of Object.entries(pinEls)) g.classList.toggle("sel", k === id);
  $("pop").classList.add("on"); refreshPop();
  if (id === "truck-el-turpial") fiesta(id);
  // Handy: das Popup liegt fest über der Karte – den Pin in die freie Fläche darüber schieben, damit man sieht, welches Lokal es ist
  if (matchMedia("(max-width:700px)").matches) {
    const m = $("mapwrap").getBoundingClientRect(), pr = $("pop").getBoundingClientRect();
    const f = Math.max(.1, (pr.top - m.top) / 2 / m.height);
    glide(p._x - vb.w / 2, p._y - f * vb.h); return histSet(id);
  }
  if (center) { glide(p._x - vb.w / 2 + vb.w * .12, p._y - vb.h / 2); return histSet(id); }
  apply();
  histSet(id);
}
function histSet(id) { try { history.replaceState(null, "", "#" + id); } catch (e) {} }
// Karte weich zum Ziel fahren (beschleunigen, abbremsen, 0.4 s); bei «Bewegung reduzieren» springen
let glideRaf = 0;
function glide(tx, ty) {
  cancelAnimationFrame(glideRaf);
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) { vb.x = tx; vb.y = ty; return apply(); }
  const x0 = vb.x, y0 = vb.y, t0 = performance.now(), T = 400;
  const ease = t => t < .5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2;
  const step = now => { const k = Math.min(1, (now - t0) / T), e = ease(k);
    vb.x = x0 + (tx - x0) * e; vb.y = y0 + (ty - y0) * e; apply(); if (k < 1) glideRaf = requestAnimationFrame(step); };
  glideRaf = requestAnimationFrame(step);
}
// Pfeil am Kartenrand, wenn der Punkt ausserhalb liegt
function edgeShow(id) {
  const e = $("edge"), d = pinEls[id]?.querySelector(".dot"); if (!d) return;
  const m = $("mapwrap").getBoundingClientRect(), r = d.getBoundingClientRect();
  const x = r.left + r.width / 2 - m.left, y = r.top + r.height / 2 - m.top, pad = 10;
  if (x >= pad && x <= m.width - pad && y >= pad && y <= m.height - pad) { e.classList.remove("on"); return; }
  const cx = m.width / 2, cy = m.height / 2, dx = x - cx, dy = y - cy;
  const k = Math.min((m.width / 2 - 28) / Math.abs(dx || 1e-6), (m.height / 2 - 28) / Math.abs(dy || 1e-6));
  const ex = cx + dx * k, ey = cy + dy * k, ang = Math.atan2(dy, dx) * 180 / Math.PI;
  e.style.left = ex + "px"; e.style.top = ey + "px";
  e.querySelector("i").style.transform = `rotate(${ang}deg)`;
  const p = places.find(q => q.id === id); e.querySelector("span").textContent = p ? p.short : "";
  e.style.flexDirection = dx < 0 ? "row" : "row-reverse";
  e.classList.add("on");
}
function close() {
  selected = null; $("pop").classList.remove("on");
  for (const g of Object.values(pinEls)) g.classList.remove("sel");
  try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {}
  apply();
}
document.addEventListener("keydown", e => { if (e.key === "Escape" && selected && !$("wheel").classList.contains("on")) close(); });

// ---------- Liste: sortieren und filtern
let sortBy = "walk", sortDir = 1, filter = "today";   // sortDir 1 = Standardrichtung der Spalte, -1 = umgekehrt
// "Jetzt offen": aktuelle Uhrzeit (Zürich) liegt in den heutigen Öffnungszeiten – nur wenn die Seite von heute ist
const zurich = () => { const f = new Intl.DateTimeFormat("de-CH", {timeZone: "Europe/Zurich", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23"}).formatToParts(new Date()); const g = t => f.find(x => x.type === t).value; return {day: `${g("year")}-${g("month")}-${g("day")}`, min: +g("hour") * 60 + +g("minute")}; };
// Nach Mitternacht: zeigt die Seite noch gestern, alle 5 Minuten nachsehen und neu laden, sobald die neue Seite da ist
setInterval(async () => {
  if (D.preview || D.date === zurich().day || document.hidden) return;
  try { const t = await (await fetch(location.href, {cache: "no-store"})).text();
    if (t.includes(`"date": "${zurich().day}"`) || t.includes(`"date":"${zurich().day}"`)) location.reload(); } catch (e) {}
}, 5 * 60 * 1000);
const toMin = t => { const [h, m] = t.split(":").map(Number); return h * 60 + m; };
// Uhr: in der Vorschau fest 12:10 am Tag der Daten
const clock = () => D.preview ? {day: D.date, min: 12 * 60 + 10} : zurich();
// Status statt Zeitspanne: «offen bis 14:00», «schliesst in 20 Min.», «öffnet 11:30»
function status(p) {
  if (!p.open) return {t: p.status ? p.status.replace(/\.$/, "") : "heute geschlossen", c: "off"};
  const m = (p.hours || "").match(/(\d{1,2}:\d{2})\s*[–-]\s*(\d{1,2}:\d{2})/); const z = clock();
  if (!m || z.day !== D.date) return {t: p.hours || "heute offen", c: ""};
  const now = z.min, a = toMin(m[1]), b = toMin(m[2]);
  if (now < a) return {t: `öffnet ${m[1]}`, c: ""};
  if (now >= b) return {t: `geschlossen seit ${m[2]}`, c: "off"};
  if (b - now <= 30) return {t: `schliesst in ${b - now} Min.`, c: "soon"};
  return {t: `offen bis ${m[2]}`, c: "on"};
}
const weak = p => /Richtwert|Screenshot|Foto|Uber Eats|Just Eat|zuri\.net/i.test((p.menuNote || "") + (p.menuFrom || ""));
// Einheiten stehen in der Kopfzeile («Gehzeit», «Preis CHF»); in der Zeile nur die Zahl, «Richtwert» wenn geschätzt
const priceHTML = p => p.typPrice == null ? "" : `${p.typPrice.toFixed(2)}${weak(p) ? "<small>Richtwert</small>" : ""}`;
const dishesOf = p => (p.dishes || []).filter(d => !d.soup && d.line !== "Buffet");
const openNow = p => { if (!p.open || !p.hours) return false; const z = clock(); if (z.day !== D.date) return false;
  const m = p.hours.match(/(\d{1,2}:\d{2})\s*[–-]\s*(\d{1,2}:\d{2})/); if (!m) return p.open; return z.min >= toMin(m[1]) && z.min < toMin(m[2]); };
try { sortBy = localStorage.getItem("zm-sort") || sortBy; sortDir = +(localStorage.getItem("zm-dir") || 1) || 1; filter = localStorage.getItem("zm-filter2") || filter; } catch (e) {}
if (filter !== "open") filter = "today";   // nur noch «Heute offen» und «Jetzt offen»; geschlossene zeigt die Karte ausgegraut
setInterval(() => { if (filter === "open") { renderList(); } }, 60000);
let query = "";
// Suche: Gross/klein, Umlaute und Akzente egal; mehrere Wörter müssen alle passen.
// Oberbegriffe finden auch die einzelnen Zutaten (Fisch -> Lachs, Thon, Egli ...).
const fold = t => String(t || "").toLowerCase().replace(/ß/g, "ss").normalize("NFD").replace(/[\u0300-\u036f]/g, "");
const SYN = {
  fisch: ["fisch", "fish", "lachs", "salmon", "thon", "thun", "tuna", "egli", "zander", "forelle", "kabeljau", "dorsch", "seelachs",
          "dorade", "wolfsbarsch", "branzino", "sardine", "sardelle", "makrele", "hering", "pangasius", "felchen", "saibling", "heilbutt",
          "tilapia", "sushi", "sashimi", "maki", "nigiri", "poke", "ceviche", "fish & chips", "fish and chips"],
  meeresfruechte: ["meeresfruchte", "seafood", "crevette", "garnele", "shrimp", "prawn", "scampi", "moules", "muschel", "calamar",
                   "tintenfisch", "octopus", "pulpo", "hummer", "krabbe", "frutti di mare"],
  fleisch: ["fleisch", "meat", "rind", "beef", "kalb", "schwein", "pork", "lamm", "lamb", "poulet", "huhn", "chicken", "pute", "truthahn",
            "turkey", "ente", "canard", "duck", "wurst", "speck", "bacon", "schinken", "steak", "hack", "bolognese", "kebab", "doner",
            "burger", "pulled", "katsu", "karaage", "cordon", "schnitzel", "kotelett", "entrecote", "chorizo", "salami"],
  poulet: ["poulet", "huhn", "hahnchen", "chicken", "pollo", "karaage", "katsu", "tikka", "chattinadu"],
  rind: ["rind", "beef", "manzo", "angus", "entrecote", "tatar", "bolognese"],
  pasta: ["pasta", "nudel", "noodle", "spaghetti", "penne", "paccheri", "casarecce", "maccheroncelli", "rigatoni", "tagliatelle",
          "linguine", "ravioli", "tortellini", "gnocchi", "lasagne", "orecchiette", "fusilli", "ramen", "udon", "pho", "pad thai"],
  pizza: ["pizza", "pinsa", "al taglio"],
  suppe: ["suppe", "soup", "pho", "ramen", "eintopf"],
  salat: ["salat", "salad", "bowl", "poke"],
  curry: ["curry", "masala", "tikka", "makhni", "korma", "dal", "chattinadu"],
  scharf: ["scharf", "spicy", "chili", "jalapeno", "hitzig", "piri piri", "sriracha", "kimchi"],
  asiatisch: ["asiat", "asia", "thai", "chines", "japan", "korea", "vietnam", "sushi", "ramen", "bao", "momo", "gyoza", "pho", "poke", "bibimbap"],
};
const SYN_KEYS = Object.keys(SYN).map(k => [fold(k), SYN[k].map(fold)]);
const isVeg = w => /^(vegi|veggie|vegetar)/.test(w), isVegan = w => /^vegan/.test(w);
// Eigenes Suchwort: überall im Text. Ergänzte Begriffe ab 5 Buchstaben ebenfalls (Räucherlachs, Thunfisch),
// kürzere nur am Wortanfang, damit z. B. «ente» nicht in «al dente» trifft.
const tCache = {};
function termsFor(w) {
  if (tCache[w]) return tCache[w];
  const out = [t => t.includes(w)];
  if (w.length >= 3) for (const [k, list] of SYN_KEYS) if (k.startsWith(w) || w.startsWith(k))
    for (const term of list) { if (term.length >= 5) out.push(t => t.includes(term));
      else { const re = new RegExp("(^|[^a-z])" + term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")); out.push(t => re.test(t)); } }
  return tCache[w] = out;
}
let qWords = [];
const dishText = d => fold([d.name, d.desc, d.line].join(" "));
const VEGAN_RE = /vegan|planted|plant[ -]based|v-leisch|beyond meat/, VEG_RE = /vegi|veggie|vegetar/;
const wordHitsDish = (w, d) => isVegan(w) ? !!(d.vegan || VEGAN_RE.test(dishText(d)))
  : isVeg(w) ? !!(d.veg || d.vegan || VEG_RE.test(dishText(d)) || VEGAN_RE.test(dishText(d)))
  : termsFor(w).some(f => f(dishText(d)));
const wordHitsPlace = (w, p) => termsFor(w).some(f => f(fold([p.name, p.hint, p.group].join(" "))));
// Ein Lokal passt, wenn alle Wörter auf das Lokal selbst passen oder ein einzelnes Gericht alle übrigen erfüllt
// («Fisch vegan» findet also nur ein Gericht, das beides ist, nicht Fisch hier und Vegan dort).
const placeLiteral = (w, p) => fold([p.name, p.hint, p.group].join(" ")).includes(w);
const dishFits = (p, d) => qWords.every(w => placeLiteral(w, p) || wordHitsDish(w, d));
const hit = p => !qWords.length || qWords.every(w => wordHitsPlace(w, p)) || (p.dishes || []).some(d => dishFits(p, d));
const matchDishes = p => qWords.length && !qWords.every(w => wordHitsPlace(w, p)) ? dishesOf(p).filter(d => dishFits(p, d)) : [];
const visible0 = p => filter === "open" ? openNow(p) : p.open;
const visible = p => visible0(p) && hit(p);
const SORT = {
  walk: (a, b) => a.walk - b.walk || a.name.localeCompare(b.name, "de"),
  name: (a, b) => a.name.localeCompare(b.name, "de"),
  price: (a, b) => (a.typPrice ?? 1e9) - (b.typPrice ?? 1e9) || a.walk - b.walk,
  // ohne Stimmen ans Ende; sonst Durchschnitt, bei Gleichstand mehr Stimmen zuerst
};
if (!SORT[sortBy]) sortBy = "walk";   // z. B. alte Einstellung «Bewertung» aus dem Browser
function renderList() {
  const cmp = SORT[sortBy] || SORT.walk;
  // Umkehren, aber Lokale ohne Preis bzw. ohne Bewertung bleiben immer am Ende
  const missing = p => (sortBy === "price" && p.typPrice == null);
  const vis = places.filter(visible).sort((a, b) => (missing(a) - missing(b)) || cmp(a, b) * sortDir);
  const isNow = p => p.kind === "trucks" || (p.kind !== "fixed" && dishesOf(p).length > 0) || (p.kind !== "fixed" && p.kind !== "trucks");
  const now = vis.filter(isNow), fixed = vis.filter(p => !isNow(p));
  const nD = now.filter(p => p.kind !== "trucks").length, nT = now.filter(p => p.kind === "trucks").length;
  const rowHTML = p => {
    const st = status(p), hits = matchDishes(p), ds = hits.length ? hits : dishesOf(p);
    let ang;
    if (p.kind === "trucks") ang = `<span class="a1">${esc(p.hint || "Foodtruck")}</span><span class="a2">Steht heute vor dem Toni-Areal</span>`;
    else if (p.kind !== "fixed" && ds.length) ang = `<span class="dl">${ds.slice(0, 3).map(d => dishCells(d)).join("")}${ds.length > 3 ? `<span class="mr">+${ds.length - 3} weitere</span>` : ""}</span>`;
    else if (p.kind !== "fixed") ang = `<span class="a1">${esc(p.status || "Tagesmenü noch nicht online")}</span>`;
    else ang = `<span class="a1">${esc(p.hint || "")}</span><span class="a2">${esc(p.group || "")}</span>`;
    if ((p.kind === "fixed" || p.kind === "trucks") && hits.length)
      ang = `<span class="dl">${hits.slice(0, 3).map(d => dishCells(d)).join("")}${hits.length > 3 ? `<span class="mr">+${hits.length - 3} weitere Treffer</span>` : ""}</span>`;
    return `<button class="row${p.open ? "" : " off"}" data-id="${esc(p.id)}">
      <span><span class="nm">${badgeSVG(p.kind)}${esc(p.name)}</span><br><span class="k st ${st.c}">${esc(st.t)}</span></span>
      <span class="sub">${ang}</span>
      <span class="num">${p.walk} Min.</span>
      <span class="num">${priceHTML(p)}</span></button>`;
  };
  const dishCells = d => `<span>${esc(d.name)}</span><i>${esc(d.price || "")}</i>`;
  const parts = [nD && `${nD} ${nD === 1 ? "Tagesmenü" : "Tagesmenüs"}`, nT && `${nT} ${nT === 1 ? "Foodtruck" : "Foodtrucks"}`].filter(Boolean).join(" · ");
  // Beide Abschnitte bleiben immer stehen (auch bei der Suche), damit die Tabelle nicht springt
  const none = `<p class="none">Keine Treffer.</p>`;
  // Die Gruppenköpfe erklären die Kartensymbole (statt einer Legende auf der Karte)
  const key = (k, t, off) => `<em class="key${off ? " off" : ""}"${off ? ' title="Heute stehen keine Foodtrucks vor dem Toni-Areal"' : ""}>${badgeSVG(k)}${t}</em>`;
  $("rows").innerHTML = `<div class="grp"><h3>Heute aktuell</h3><span title="${esc(parts)}">${now.length}</span><span class="keys">${key("daily", "Tagesmenü")}${key("trucks", nT ? "Foodtruck vor dem Toni-Areal" : "heute kein Foodtruck", !nT)}</span></div>` + (now.length ? now.map(rowHTML).join("") : none)
    + `<div class="grp"><h3>Feste Karte</h3><span>${fixed.length}</span><span class="keys">${key("fixed", "immer gleiche Karte")}</span></div>` + (fixed.length ? fixed.map(rowHTML).join("") : none);
  $("count").textContent = `${vis.length} ${vis.length === 1 ? "Lokal" : "Lokale"}${filter === "today" ? " heute offen" : filter === "open" ? " jetzt offen" : ""}`;
  for (const p of places) { pinEls[p.id].classList.toggle("dim", !visible0(p)); pinEls[p.id].classList.toggle("gone", !hit(p)); }
  $("rows").querySelectorAll("[data-id]").forEach(b => {
    b.addEventListener("click", () => { if (!wide.matches) $("mapwrap").scrollIntoView({behavior:"smooth", block:"start"}); open(b.dataset.id, true); });
    b.addEventListener("mouseenter", () => { pinEls[b.dataset.id]?.classList.add("hl"); edgeShow(b.dataset.id); });
    b.addEventListener("mouseleave", () => { pinEls[b.dataset.id]?.classList.remove("hl"); $("edge").classList.remove("on"); });
  });

}
const seg = (attr, set) => document.querySelectorAll(`[${attr}]`).forEach(b => {
  b.addEventListener("click", () => { set(b.getAttribute(attr)); sync(); renderList(); });
});
// Standardrichtung je Spalte: Gehzeit/Preis aufsteigend, Bewertung beste zuerst, Lokal A–Z
const DIR_LABEL = {walk: ["kürzeste zuerst", "längste zuerst"], price: ["günstigste zuerst", "teuerste zuerst"], name: ["A–Z", "Z–A"]};
const UP = {walk: true, price: true, name: true};   // zeigt der Pfeil im Standard nach oben (aufsteigend)?
function sync() {
  document.querySelectorAll("[data-s]").forEach(x => {
    const on = x.dataset.s === sortBy, k = x.dataset.s;
    const asc = UP[k] === (sortDir === 1);
    if (!x.dataset.label) x.dataset.label = x.textContent;
    const lab = x.dataset.short ? `<span class="long">${esc(x.dataset.label)}</span><span class="short">${esc(x.dataset.short)}</span>` : esc(x.dataset.label);
    x.innerHTML = lab + (on ? `<span class="dir" aria-hidden="true">${asc ? "↑" : "↓"}</span>` : "");
    if (on) x.setAttribute("aria-sort", asc ? "ascending" : "descending"); else x.removeAttribute("aria-sort");
    x.title = on ? `Sortiert: ${DIR_LABEL[k][sortDir === 1 ? 0 : 1]} – nochmals klicken kehrt um` : `Nach ${x.dataset.label} sortieren`;
  });
  document.querySelectorAll("[data-f]").forEach(x => x.setAttribute("aria-pressed", x.dataset.f === filter));
  try { localStorage.setItem("zm-sort", sortBy); localStorage.setItem("zm-dir", sortDir); localStorage.setItem("zm-filter2", filter); } catch (e) {}
}
seg("data-s", v => { sortDir = v === sortBy ? -sortDir : 1; sortBy = v; }); seg("data-f", v => filter = v);

// ---------- Glücksrad
let wMode = "open", wCheap = false, wRot = 0, wSpin = false, wList = [], wTotal = 0;
// Alle passenden Lokale kommen ins Rad (keine Obergrenze mehr); «Ab 4 Punkten»: Durchschnitt mindestens 4
// Rad nimmt, was die Liste gerade zeigt (Filter und Suche), plus die eigenen Optionen
const wPick = () => { const all = places.filter(p => p.open && visible0(p) && hit(p) && (wMode === "near" ? p.walk < 10 : true) && (!wCheap || (p.typPrice != null && p.typPrice < 20))); wTotal = all.length;
  return all.sort((a, b) => a.name.localeCompare(b.name, "de")); };
function wDraw() {
  wList = wPick(); const n = wList.length, svg = $("wheel-svg");
  // Auswahl aus der Liste sichtbar machen: Suche und Filter, die das Rad einschränken
  const FN = {open: "jetzt offen"}, sc = $("wheel-scope");
  const scope = [query ? `Suche «${esc(query)}»` : "", FN[filter] || ""].filter(Boolean);
  sc.hidden = !scope.length;
  sc.innerHTML = scope.length ? `<span>Nur aus deiner Auswahl: <b>${scope.join(" · ")}</b></span><button type="button" id="wheel-all">Alle zeigen</button>` : "";
  if (scope.length) $("wheel-all").onclick = () => {
    $("q").value = ""; $("q").dispatchEvent(new Event("input", {bubbles: true}));
    if (FN[filter]) document.querySelector('[data-f="today"]').click();
    wDraw(); };
  document.querySelectorAll("[data-w]").forEach(b => b.setAttribute("aria-pressed", b.dataset.w === wMode));
  $("wheel-cheap").setAttribute("aria-pressed", wCheap);
  $("wheel-go").disabled = n < 2;
  if (n < 2) { svg.innerHTML = '<circle r="98" fill="#111" stroke="#333"/>'; $("wheel-res").textContent = n ? "Nur " + wList[0].name + " – da gibt's nichts zu losen." : wCheap ? "Kein offenes Lokal passt zu dieser Auswahl." : "Gerade ist nichts offen."; return; }
  const a = 2 * Math.PI / n, pt = t => `${(98 * Math.sin(t)).toFixed(2)} ${(-98 * Math.cos(t)).toFixed(2)}`;
  const fs = Math.max(7, Math.min(11, 150 / n));
  // eine Schriftgrösse für alle Felder: so gross, dass auch der längste Name zwischen Nabe und Rand passt
  // lange Namen auf zwei Zeilen statt abschneiden (Umbruch am Leerzeichen nahe der Mitte)
  const wLines = nm => { if (nm.length <= 13 || !nm.includes(" ")) return [nm.length > 18 ? nm.slice(0, 17) + "…" : nm];
    let best = -1; for (let i = 0; i < nm.length; i++) if (nm[i] === " " && (best < 0 || Math.abs(i - nm.length / 2) < Math.abs(best - nm.length / 2))) best = i;
    return [nm.slice(0, best), nm.slice(best + 1)].map(l => l.length > 18 ? l.slice(0, 17) + "…" : l); };
  const longest = Math.max(...wList.map(p => Math.max(...wLines(p.name).map(l => l.length))));
  const fsAll = Math.max(6, Math.min(fs, 64 / (longest * .62)));
  svg.innerHTML = wList.map((p, i) => {
    let [c, ink] = WCOL[i % WCOL.length]; if (i === n - 1 && i % WCOL.length === 0) [c, ink] = WCOL[3];
    const mid = (i + .5) * a * 180 / Math.PI, ls = wLines(p.name);
    return `<path d="M0 0L${pt(i * a)}A98 98 0 ${a > Math.PI ? 1 : 0} 1 ${pt((i + 1) * a)}Z" fill="${c}" stroke="#000" stroke-width=".8"/>`
      + (n > 12 ? "" : `<text transform="${mid > 180 ? `rotate(${(mid + 90).toFixed(2)}) translate(-92 0)` : `rotate(${(mid - 90).toFixed(2)}) translate(92 0)`}" text-anchor="${mid > 180 ? "start" : "end"}" dominant-baseline="middle" fill="${ink}" font-size="${fsAll.toFixed(1)}" font-weight="600" letter-spacing=".2">${ls.length < 2 ? esc(ls[0]) : ls.map((l, k) => `<tspan x="0" dy="${k ? "1.1em" : "-.55em"}">${esc(l)}</tspan>`).join("")}</text>`);
  }).join("") + '<circle r="98" fill="none" stroke="#fff" stroke-width="1.5"/>';
  $("wheel-res").textContent = n + " Lokale im Rad" + (n > 12 ? " – Namen erst nach dem Drehen." : ".");
}
function wOpen() { wDraw(); $("wheel").classList.add("on"); $("wheel-go").focus(); }
function wClose() { $("wheel").classList.remove("on"); $("spinbtn").focus(); }
function wGo() {
  if (wSpin || wList.length < 2) return;
  wSpin = true; $("wheel-go").disabled = true; $("wheel-res").textContent = "…";
  const n = wList.length, k = Math.floor(Math.random() * n), seg = 360 / n;
  const target = 360 - (k + .15 + Math.random() * .7) * seg;   // Segment k landet unter dem Zeiger
  wRot += 360 * 5 + ((target - wRot % 360) + 360) % 360;
  $("wheel-svg").style.transform = `rotate(${wRot}deg)`;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  setTimeout(() => {
    wSpin = false; $("wheel-go").disabled = false; const p = wList[k];
    const info = [p.kind === "fixed" ? p.group : p.kind === "trucks" ? ["Foodtruck", p.hint].filter(Boolean).join(" · ") : p.dishes.filter(d => !d.soup).slice(0, 2).map(d => d.name).join(" · "), p.walk + " Min. zu Fuss"].filter(Boolean).join(" · ");
    $("wheel-res").innerHTML = `<b>${esc(p.name)}</b>${esc(info)}<br><button type="button" id="wheel-show">Auf der Karte zeigen</button>`;
    $("wheel-show").onclick = () => { wClose(); if (!wide.matches) $("mapwrap").scrollIntoView({behavior: "smooth", block: "start"}); open(p.id, true); };
  }, reduce ? 50 : 4300);
}
$("spinbtn").addEventListener("click", wOpen);
// Rädchen im Knopf: dreht ruhig (1 Umdrehung / 12 s); beim Hovern beschleunigt es zügig auf 1.5 Umdrehungen / s und rollt danach aus
(() => {
  const btn = $("spinbtn"), ico = btn.querySelector("svg");
  if (!ico || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const SLOW = 30, FAST = 540;          // Grad pro Sekunde
  let ang = 0, v = SLOW, target = SLOW, last = 0;
  const on = () => { target = FAST; }, off = () => { target = SLOW; };
  btn.addEventListener("pointerenter", on); btn.addEventListener("pointerleave", off);
  btn.addEventListener("focus", () => { if (btn.matches(":focus-visible")) on(); }); btn.addEventListener("blur", off);
  const step = t => {
    const dt = last ? Math.min(.05, (t - last) / 1000) : 0; last = t;
    // zügig und gleichmässig beschleunigen (≈0.5 s bis voll) und sanft auf die Grundgeschwindigkeit ausrollen (≈2 s)
    const acc = target > v ? 1000 : 250;   // Grad pro Sekunde²
    v = target > v ? Math.min(target, v + acc * dt) : Math.max(target, v - acc * dt);
    ang = (ang + v * dt) % 360;
    ico.style.transform = `rotate(${ang.toFixed(2)}deg)`;
    requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
})();
$("wheel-x").addEventListener("click", wClose);
$("wheel-go").addEventListener("click", wGo);
$("wheel-new").addEventListener("click", () => { if (!wSpin) wDraw(); });
$("wheel").addEventListener("click", e => { if (e.target.id === "wheel") wClose(); });
document.querySelectorAll("[data-w]").forEach(b => b.addEventListener("click", () => { if (!wSpin) { wMode = b.dataset.w; wDraw(); } }));
$("wheel-cheap").addEventListener("click", () => { if (!wSpin) { wCheap = !wCheap; wDraw(); } });
document.addEventListener("keydown", e => { if (e.key === "Escape" && $("wheel").classList.contains("on")) wClose(); });
// Welche Schrift ist aktiv? (lokal installierte Helvetica Neue LT Pro oder Ersatzschrift)
(async () => {
  let ok = false;
  try { await document.fonts.load('300 16px "Nose Helvetica"'); ok = [...document.fonts].some(f => f.family.replace(/"/g, "") === "Nose Helvetica" && f.status === "loaded"); } catch (e) {}
  $("fontinfo").textContent = ok ? "Schrift: Helvetica Neue LT Pro (auf diesem Gerät installiert)." : "Schrift: Ersatzschrift (Helvetica Neue LT Pro ist auf diesem Gerät nicht installiert oder nicht freigegeben).";
})();
for (const [id, g] of Object.entries(pinEls)) {
  g.addEventListener("mouseenter", () => document.querySelector(`.row[data-id="${CSS.escape(id)}"]`)?.classList.add("hl"));
  g.addEventListener("mouseleave", () => document.querySelector(`.row[data-id="${CSS.escape(id)}"]`)?.classList.remove("hl"));
}
$("q").addEventListener("input", e => {
  const r = $("rows"), q = e.target.value.trim().toLowerCase();
  if (q && !query) r.style.minHeight = r.offsetHeight + "px";   // Höhe halten: die Seite darunter rutscht nicht nach
  if (!q) r.style.minHeight = "";
  query = q; qWords = fold(q).split(/\s+/).filter(Boolean); renderList();
});
if (D.preview) { const n = document.createElement("div"); n.className = "prevnote"; n.textContent = `Vorschau · Daten vom ${D.dateLabel}, Uhrzeit 12:10 angenommen`; document.body.prepend(n); }
sync(); home(); renderList();
const h = decodeURIComponent(location.hash.slice(1));
if (places.some(p => p.id === h)) open(h, true);



// Kleines Extra: El Turpial (venezolanische Arepas) – Konfetti in den Farben Venezuelas und 4 Sekunden Joropo.
// Die Melodie ist eigens geschrieben und wird im Browser erzeugt (keine Aufnahme, keine Datei).
const FIESTA_KEY = "zm-fiesta", MUTE_KEY = "zm-mute";
const fstore = { get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
                set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} } };
let fiestaCtx = null, fiestaStop = null;
function fiesta(id) {
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) confetti(id);
  const today = D.preview ? "" : D.date;
  if (fstore.get(MUTE_KEY) === "1" || (today && fstore.get(FIESTA_KEY) === today)) return;
  if (today) fstore.set(FIESTA_KEY, today);
  joropo();
}
function confetti(id) {
  const wrap = $("mapwrap"), d = pinEls[id]?.querySelector(".dot"); if (!d) return;
  const m = wrap.getBoundingClientRect(), r = d.getBoundingClientRect();
  const cx = r.left + r.width / 2 - m.left, cy = r.top + r.height / 2 - m.top;
  const cv = document.createElement("canvas"), dpr = devicePixelRatio || 1;
  cv.className = "fiesta"; cv.width = m.width * dpr; cv.height = m.height * dpr; wrap.appendChild(cv);
  const g = cv.getContext("2d"); g.scale(dpr, dpr);
  const COL = ["#ffcc00", "#00247d", "#cf142b", "#ffffff"];
  const bits = Array.from({length: 70}, () => { const a = Math.random() * Math.PI * 2, v = 2.5 + Math.random() * 4.5;
    return {x: cx, y: cy, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 2, r: Math.random() * 6, vr: (Math.random() - .5) * .4,
            w: 4 + Math.random() * 4, h: 2 + Math.random() * 3, c: COL[Math.floor(Math.random() * COL.length)]}; });
  const t0 = performance.now(), T = 1400;
  const step = now => { const k = (now - t0) / T; g.clearRect(0, 0, m.width, m.height);
    if (k >= 1) return cv.remove();
    g.globalAlpha = 1 - k * k;
    for (const b of bits) { b.vy += .12; b.vx *= .985; b.x += b.vx; b.y += b.vy; b.r += b.vr;
      g.save(); g.translate(b.x, b.y); g.rotate(b.r); g.fillStyle = b.c; g.fillRect(-b.w / 2, -b.h / 2, b.w, b.h); g.restore(); }
    requestAnimationFrame(step); };
  requestAnimationFrame(step);
}
function joropo() {
  const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
  if (fiestaStop) fiestaStop();
  const ac = fiestaCtx || (fiestaCtx = new AC()); ac.resume?.();
  const out = ac.createGain(), t0 = ac.currentTime + .05, LEN = 4, E = .15;   // Achtel bei etwa 200 Schlägen pro Minute
  out.gain.setValueAtTime(.0001, t0); out.gain.exponentialRampToValueAtTime(.5, t0 + .05);
  out.gain.setValueAtTime(.5, t0 + LEN - .5); out.gain.exponentialRampToValueAtTime(.0001, t0 + LEN);
  out.connect(ac.destination);
  const hz = m => 440 * 2 ** ((m - 69) / 12);
  const pluck = (m, t, dur, vol, type) => { const o = ac.createOscillator(), f = ac.createBiquadFilter(), v = ac.createGain();
    o.type = type; o.frequency.value = hz(m); f.type = "lowpass"; f.frequency.setValueAtTime(4000, t); f.frequency.exponentialRampToValueAtTime(600, t + dur);
    v.gain.setValueAtTime(vol, t); v.gain.exponentialRampToValueAtTime(.0001, t + dur);
    o.connect(f).connect(v).connect(out); o.start(t); o.stop(t + dur + .02); };
  const noise = ac.createBuffer(1, ac.sampleRate * .08, ac.sampleRate), nd = noise.getChannelData(0);
  for (let i = 0; i < nd.length; i++) nd[i] = (Math.random() * 2 - 1) * (1 - i / nd.length);
  const shake = (t, vol) => { const s = ac.createBufferSource(), f = ac.createBiquadFilter(), v = ac.createGain();
    s.buffer = noise; f.type = "highpass"; f.frequency.value = 5000; v.gain.value = vol; s.connect(f).connect(v).connect(out); s.start(t); };
  // Akkorde (Cuatro): D, D, A7, D – je ein Takt zu 6 Achteln, Betonung im Joropo-Wechsel 3/4 und 6/8
  const CH = {D: [62, 66, 69, 74], A7: [61, 64, 67, 69]}, bars = ["D", "D", "A7", "A7", "D"];
  const strum = [1, 0, 1, 1, 0, 1];
  bars.forEach((c, b) => strum.forEach((on, i) => { const t = t0 + (b * 6 + i) * E; if (t > t0 + LEN) return;
    shake(t, i % 3 === 0 ? .35 : .18);
    if (on) CH[c].forEach((m, j) => pluck(m, t + j * .012, .22, .07, "sawtooth")); }));
  // Melodie (Harfe), eigene Linie über den Akkorden
  const MEL = [81, 78, 81, 83, 81, 78, 76, 79, 83, 81, 79, 76, 73, 76, 81, 79, 76, 73, 74, 78, 81, 86, 0, 0, 86];
  MEL.forEach((m, i) => { if (m) pluck(m, t0 + i * E, i === MEL.length - 1 ? .9 : .3, .16, "triangle"); });
  const stop = () => { try { out.gain.cancelScheduledValues(ac.currentTime); out.gain.setTargetAtTime(.0001, ac.currentTime, .05); } catch (e) {}
    setTimeout(() => out.disconnect(), 300); hideMute(); fiestaStop = null; };
  fiestaStop = stop; showMute(); setTimeout(() => { if (fiestaStop === stop) { hideMute(); fiestaStop = null; } }, LEN * 1000);
}
function showMute() {
  let b = $("fiesta-mute");
  if (!b) { b = document.createElement("button"); b.id = "fiesta-mute"; b.type = "button"; b.className = "fiesta-mute";
    b.textContent = "Ton aus"; b.title = "Musik bei El Turpial ausschalten";
    b.onclick = () => { fstore.set(MUTE_KEY, "1"); fiestaStop?.(); }; $("mapwrap").appendChild(b); }
  b.hidden = false;
}
function hideMute() { const b = $("fiesta-mute"); if (b) b.hidden = true; }
}
