// Zmittag-Bewertungen: 1 bis 5 Punkte pro Lokal, eine Stimme pro Gerät (änderbar).
// Das Gerät schickt eine zufällige ID, die nur in seinem Browser gespeichert ist – keine Personendaten.
//
//   GET  /scores                 -> { scores: { <lokal>: { avg, n } }, mine: { <lokal>: score } }  (mine mit ?device=)
//   PUT  /vote  {device, place, score}   score 1–5 setzt/ändert, score 0 nimmt die Stimme zurück

const DEVICE = /^[a-f0-9]{32}$/;
const PLACE = /^[a-z0-9][a-z0-9-]{0,63}$/;

function cors(req, env) {
  const origin = req.headers.get("Origin") || "";
  const allowed = (env.ALLOWED_ORIGINS || "").split(",").map(s => s.trim()).filter(Boolean);
  const ok = allowed.includes(origin);
  return {
    "Access-Control-Allow-Origin": ok ? origin : allowed[0] || "null",
    "Access-Control-Allow-Methods": "GET, PUT, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Max-Age": "86400",
    "Vary": "Origin",
  };
}

const json = (body, status, headers) =>
  new Response(JSON.stringify(body), { status, headers: { ...headers, "Content-Type": "application/json", "Cache-Control": "no-store" } });

async function scores(env, device) {
  const agg = await env.DB.prepare("SELECT place, AVG(score) AS avg, COUNT(*) AS n FROM votes GROUP BY place").all();
  const out = {};
  for (const r of agg.results) out[r.place] = { avg: Math.round(r.avg * 10) / 10, n: r.n };
  const mine = {};
  if (device && DEVICE.test(device)) {
    const m = await env.DB.prepare("SELECT place, score FROM votes WHERE device = ?").bind(device).all();
    for (const r of m.results) mine[r.place] = r.score;
  }
  return { scores: out, mine };
}

export default {
  async fetch(req, env) {
    const h = cors(req, env), url = new URL(req.url);
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: h });
    try {
      if (req.method === "GET" && url.pathname === "/scores") {
        return json(await scores(env, url.searchParams.get("device")), 200, h);
      }
      if (req.method === "PUT" && url.pathname === "/vote") {
        const origin = req.headers.get("Origin") || "";
        if (!(env.ALLOWED_ORIGINS || "").split(",").map(s => s.trim()).includes(origin)) return json({ error: "origin" }, 403, h);
        let b; try { b = await req.json(); } catch { return json({ error: "json" }, 400, h); }
        const { device, place } = b || {}, score = Number(b?.score);
        if (!DEVICE.test(device || "") || !PLACE.test(place || "") || !Number.isInteger(score) || score < 0 || score > 5)
          return json({ error: "input" }, 400, h);
        if (score === 0) await env.DB.prepare("DELETE FROM votes WHERE device = ? AND place = ?").bind(device, place).run();
        else await env.DB.prepare(
          "INSERT INTO votes (device, place, score, updated) VALUES (?, ?, ?, ?) " +
          "ON CONFLICT(device, place) DO UPDATE SET score = excluded.score, updated = excluded.updated"
        ).bind(device, place, score, new Date().toISOString()).run();
        return json(await scores(env, device), 200, h);
      }
      return json({ error: "not found" }, 404, h);
    } catch (e) {
      return json({ error: "server" }, 503, h);   // z. B. Tageslimit des Gratisplans erreicht
    }
  },
};
