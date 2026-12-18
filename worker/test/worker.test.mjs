// Testet den Worker mit einer echten SQLite-Datenbank (node:sqlite) statt D1
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import worker from "../src/index.js";

function d1() {
  const db = new DatabaseSync(":memory:");
  db.exec(readFileSync(new URL("../migrations/0001_votes.sql", import.meta.url), "utf8"));
  return { prepare(sql) { let args = []; const st = db.prepare(sql);
    const o = { bind(...a) { args = a; return o; }, async all() { return { results: st.all(...args) }; }, async run() { st.run(...args); return {}; } };
    return o; } };
}
const env = () => ({ DB: d1(), ALLOWED_ORIGINS: "https://henrikdesign.github.io" });
const O = { Origin: "https://henrikdesign.github.io", "Content-Type": "application/json" };
const A = "a".repeat(32), B = "b".repeat(32);
const vote = (e, device, place, score, origin = O) =>
  worker.fetch(new Request("https://w/vote", { method: "PUT", headers: origin, body: JSON.stringify({ device, place, score }) }), e);

test("eine Stimme pro Gerät, änderbar und zurücknehmbar", async () => {
  const e = env();
  await vote(e, A, "molki", 5); await vote(e, B, "molki", 2);
  let r = await (await vote(e, A, "molki", 3)).json();          // Gerät A ändert seine Stimme
  assert.deepEqual(r.scores.molki, { avg: 2.5, n: 2 });
  assert.equal(r.mine.molki, 3);
  r = await (await vote(e, A, "molki", 0)).json();               // zurücknehmen
  assert.deepEqual(r.scores.molki, { avg: 2, n: 1 });
  assert.equal(r.mine.molki, undefined);
});

test("ungültige Eingaben und fremde Seiten werden abgewiesen", async () => {
  const e = env();
  assert.equal((await vote(e, A, "molki", 6)).status, 400);
  assert.equal((await vote(e, "kurz", "molki", 4)).status, 400);
  assert.equal((await vote(e, A, "Molki!", 4)).status, 400);
  assert.equal((await vote(e, A, "molki", 4, { ...O, Origin: "https://boese.example" })).status, 403);
  const r = await (await worker.fetch(new Request("https://w/scores?device=" + A), e)).json();
  assert.deepEqual(r, { scores: {}, mine: {} });
});
