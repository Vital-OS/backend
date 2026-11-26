import { createRequire } from "node:module";
import { test } from "node:test";
import assert from "node:assert/strict";

const require = createRequire(import.meta.url);
const { reflect, validateInput, loadSystemPrompt } = require("../../functions/journal/voice-agent.js");

function fakeDb() {
  const docs = new Map();
  const ref = (...parts) => ({ path: parts.join("/"), collection(n) { return ref(...parts, n); }, doc(n) { return ref(...parts, n); } });
  const snap = (v) => ({ exists: v !== undefined, get: (k) => v?.[k], data: () => v });
  return {
    collection: (n) => ref(n),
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
