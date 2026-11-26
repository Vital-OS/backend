import { createRequire } from "node:module";
import { test } from "node:test";
import assert from "node:assert/strict";

const require = createRequire(import.meta.url);
const { reflect, validateInput, loadSystemPrompt, countWords, nextBatchAt, queueFromJournalWrite, runAutoQueue } = require("../../functions/journal/voice-agent.js");

function fakeDb() {
  const docs = new Map();
  const ref = (...parts) => ({ path: parts.join("/"), collection(n) { return ref(...parts, n); }, doc(n) { return ref(...parts, n); } });
  const snap = (v) => ({ exists: v !== undefined, get: (k) => v?.[k], data: () => v });
  const ref2 = (...parts) => ({ ...ref(...parts), get: async () => snap(docs.get(parts.join("/"))), set: async (v, o = {}) => docs.set(parts.join("/"), o.merge ? { ...(docs.get(parts.join("/")) || {}), ...v } : v),
    collection(n) { return col(...parts, n); }, doc(n) { return ref2(...parts, n); } });
  let auto = 0;
  const col = (...parts) => ({ path: parts.join("/"), doc: (n) => ref2(...parts, n),
    add: async (v) => { const id = `auto${++auto}`; docs.set([...parts, id].join("/"), v); return ref2(...parts, id); },
    where: (field, op, value) => ({ limit: () => ({ get: async () => ({ docs: [...docs.entries()]
      .filter(([k, v]) => k.split("/").length === parts.length + 1 && k.startsWith(`${parts.join("/")}/`) && v[field] instanceof Date && v[field] <= value)
      .map(([k, v]) => ({ ref: ref2(...k.split("/")), data: () => v })) }) }) }) });
  const real = ref;
  return {
    collection: (n) => ({ ...real(n), ...col(n) }),
    runTransaction: (fn) => fn({ get: async (d) => snap(docs.get(d.path)), set: (d, v, o = {}) => docs.set(d.path, o.merge ? { ...(docs.get(d.path) || {}), ...v } : v) }),
    peek: (p) => docs.get(p), seed: (p, v) => docs.set(p, v),
  };
}
const now = new Date("2026-11-26T12:00:00Z");
const base = { mode: "reflect", stage: "submit", date: "2026-11-26", context: "Ich schiebe das Training seit Tagen.", history: [] };
const ok = (text) => async (url, init) => ({ ok: true, json: async () => ({ candidates: [{ content: { parts: [{ text }] } }], _sent: JSON.parse(init.body) }) });

test("system prompt is the VOICE-GPT document", () => {
  assert.match(loadSystemPrompt(), /^# VOICE-GPT/);
  assert.match(loadSystemPrompt(), /STOP\. SUBMIT\. STRUGGLE\. STRIKE\./);
});

test("validates stage and history", () => {
  assert.throws(() => validateInput({ ...base, stage: "x" }), /stage_invalid/);
  assert.throws(() => validateInput({ ...base, history: [{ role: "system", text: "x" }] }), /history_invalid/);
  assert.throws(() => validateInput({ ...base, context: " " }), /voice_empty/);
});

test("reflect sends system prompt, books quota on channel voice", async () => {
  const db = fakeDb();
  let sent;
  const res = await reflect({ db, uid: "u", data: base, apiKey: "k", now, fetchImpl: async (u, init) => { sent = JSON.parse(init.body); return ok("Welche Frucht?")(u, init); } });
  assert.equal(res.reply, "Welche Frucht?");
  assert.match(sent.systemInstruction.parts[0].text, /VOICE-GPT/);
  const q = db.peek("smartLoggingQuotas/u/days/2026-11-26");
  assert.equal(q.used, 1);
  assert.equal(q.byChannel.voice.used, 1);
});

test("quota exhausted blocks, provider error refunds", async () => {
  const db = fakeDb();
  db.seed("smartLoggingQuotas/u/days/2026-11-26", { used: 1, reserved: 0 });
  await assert.rejects(reflect({ db, uid: "u", data: base, apiKey: "k", now, fetchImpl: ok("x") }), /voice_daily_quota_reached/);
  const db2 = fakeDb();
  await assert.rejects(reflect({ db: db2, uid: "u", data: base, apiKey: "k", now, fetchImpl: async () => ({ ok: false, status: 503 }) }), /provider_http_503/);
  assert.equal(db2.peek("smartLoggingQuotas/u/days/2026-11-26").used, 0);
});

const words = (n) => Array.from({ length: n }, (_, i) => `wort${i}`).join(" ");

test("countWords and batch time (21:30 Vienna, DST-safe)", () => {
  assert.equal(countWords("Heute: Training, 3x5 Kniebeugen – gut!"), 5);
  assert.equal(nextBatchAt(new Date("2026-11-26T12:00:00Z")).toISOString(), "2026-11-26T20:30:00.000Z");
  assert.equal(nextBatchAt(new Date("2026-11-26T21:00:00Z")).toISOString(), "2026-11-27T20:30:00.000Z");
  assert.equal(nextBatchAt(new Date("2026-07-01T12:00:00Z")).toISOString(), "2026-07-01T19:30:00.000Z");
});

test("queue is opt-in, long vs short, ignores own voice entries", async () => {
  const db = fakeDb();
  assert.equal(await queueFromJournalWrite({ db, uid: "u", entryId: "e1", after: { text: words(300), date: "2026-11-26" }, now }), "disabled");
  db.seed("journal/u/settings/voice", { auto: true });
  assert.equal(await queueFromJournalWrite({ db, uid: "u", entryId: "e1", after: { text: words(300), date: "2026-11-26" }, now }), "long");
  assert.equal(db.peek("voiceQueue/u__e1").dueAt.toISOString(), "2026-11-26T12:30:00.000Z");
  assert.equal(await queueFromJournalWrite({ db, uid: "u", entryId: "e2", after: { text: words(40), date: "2026-11-26" }, now }), "short");
  assert.equal(await queueFromJournalWrite({ db, uid: "u", entryId: "e3", after: { text: words(400), tags: ["voice", "stop"] }, now }), "skipped");
});

test("scheduler reflects long entries singly, batches short ones, stores reflections", async () => {
  const db = fakeDb();
  db.seed("journal/u/settings/voice", { auto: true });
  db.seed("smartLoggingEntitlements/u", { tier: "operate", active: true, dailyLimit: 10 });
  for (const [id, n] of [["e1", 300], ["e2", 40], ["e3", 60]]) {
    db.seed(`fitness/u/journal/${id}`, { text: words(n), date: "2026-11-26" });
    await queueFromJournalWrite({ db, uid: "u", entryId: id, after: { text: words(n), date: "2026-11-26" }, now });
  }
  let calls = 0;
  const later = new Date("2026-11-26T21:00:00Z");
  const res = await runAutoQueue({ db, apiKey: "k", now: later, fetchImpl: async (u, init) => { calls += 1; return ok(`Spiegel ${calls}`)(u, init); } });
  assert.equal(res.processed, 2);
  assert.equal(calls, 2);
  assert.deepEqual(db.peek("journal/u/voiceReflections/auto2").sourceIds, ["e2", "e3"]);
  assert.equal(db.peek("voiceQueue/u__e1").status, "done");
  assert.equal(await queueFromJournalWrite({ db, uid: "u", entryId: "e1", after: { text: words(300) }, now: later }), "unchanged");
});

test("own key (BYOK): no quota, own key used, ping works", async () => {
  const db = fakeDb();
  const own = "AIzaOwnKey_abcdefghijklmnopqrstuvwxyz0123";
  db.seed("journal/u/settings/ai", { geminiKey: own });
  db.seed("smartLoggingQuotas/u/days/2026-11-26", { used: 1, reserved: 0 });
  let usedKey;
  const fetchImpl = async (u, init) => { usedKey = init.headers["x-goog-api-key"]; return ok("OK")(u, init); };
  const res = await reflect({ db, uid: "u", data: base, apiKey: "server", now, fetchImpl });
  assert.equal(usedKey, own);
  assert.equal(res.ownKey, true);
  assert.equal(db.peek("smartLoggingQuotas/u/days/2026-11-26").used, 1);
  assert.equal((await reflect({ db, uid: "u", data: { mode: "ping" }, apiKey: "", now, fetchImpl })).reply, "OK");
  await assert.rejects(reflect({ db: fakeDb(), uid: "u", data: { mode: "ping" }, apiKey: "server", now, fetchImpl }), /voice_own_key_missing/);
});
