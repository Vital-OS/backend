// VOICE-GPT: Reflexionspartner hinter dem Voice-Modul (journal-dev, #voice).
// Systemprompt = voice-gpt.md (wörtlich). Zählt gegen dasselbe Tages-KI-Kontingent
// wie der Smart Logger (Kanal "voice"). Interaktive Gespräche werden serverseitig nicht gespeichert.
// Auto-Modus (Opt-in journal/{uid}/settings/voice.auto): Journal-Einträge ab AUTO_WORDS Wörtern werden
// nach AUTO_QUIET_MIN Minuten Ruhe einzeln gespiegelt, kürzere einmal täglich um AUTO_BATCH_HOUR gesammelt.
// Ergebnisse: journal/{uid}/voiceReflections/{id}. Queue: voiceQueue/{uid}__{entryId}.
const { readFileSync } = require("node:fs");
const { createHash } = require("node:crypto");
const { join } = require("node:path");
const { HttpsError } = require("firebase-functions/v1/https");
const { dayKey, quotaPolicy, providerUsageFrom } = require("./smart-log");

const MODEL = "gemini-2.5-flash";
const CHANNEL = "voice";
const STAGES = new Set(["stop", "submit", "struggle", "strike"]);
// BYOK: eigener Gemini-Key des Nutzers in journal/{uid}/settings/ai.geminiKey (Owner-Rule).
// Mit eigenem Key kein Tageskontingent, abgerechnet wird über den Key des Nutzers.
const KEY_PATTERN = /^[A-Za-z0-9_-]{30,80}$/;
async function userKey(db, uid) {
  try {
    const snap = await db.collection("journal").doc(uid).collection("settings").doc("ai").get();
    const key = snap.exists ? String(snap.get("geminiKey") || "").trim() : "";
    return KEY_PATTERN.test(key) ? key : "";
  } catch { return ""; }
}
const MAX_CONTEXT = 16000;
const MAX_TURN = 4000;
const MAX_TURNS = 30;
const AUTO_WORDS = 250;
const AUTO_QUIET_MIN = 30;
const AUTO_BATCH_HOUR = 21; // 21:30 Europe/Vienna
const TIME_ZONE = "Europe/Vienna";
let systemPrompt = null;
const loadSystemPrompt = () => (systemPrompt ??= readFileSync(join(__dirname, "voice-gpt.md"), "utf8"));

function validateInput(data) {
  if (data.mode === "ping") return { mode: "ping", stage: "stop", date: "", context: "", history: [] };
  const mode = data.mode === "stack" ? "stack" : "reflect";
  if (!STAGES.has(data.stage)) throw new HttpsError("invalid-argument", "stage_invalid");
  if (typeof data.date !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(data.date)) throw new HttpsError("invalid-argument", "date_invalid");
  if (typeof data.context !== "string" || data.context.length > MAX_CONTEXT) throw new HttpsError("invalid-argument", "context_invalid");
  const history = Array.isArray(data.history) ? data.history : [];
  if (history.length > MAX_TURNS || history.some((t) => !t || !["user", "model"].includes(t.role)
      || typeof t.text !== "string" || !t.text.trim() || t.text.length > MAX_TURN)) {
    throw new HttpsError("invalid-argument", "history_invalid");
  }
  if (!data.context.trim() && !history.some((t) => t.role === "user")) throw new HttpsError("invalid-argument", "voice_empty");
  return { mode, stage: data.stage, date: data.date, context: data.context, history: history.map(({ role, text }) => ({ role, text })) };
}

function contentsFor({ mode, stage, date, context, history }) {
  const task = mode === "stack"
    ? "Erstelle jetzt den VOICE STACK nach Abschnitt 10 (STACK OUTPUT) als Markdown. Nutze nur, was ich geschrieben habe; markiere Offenes und nicht bestätigte Interpretationen ausdrücklich. REVIEW bleibt offen, solange keine Umsetzung berichtet ist."
    : `Ich bin gerade in der Phase ${stage.toUpperCase()}. Spiegle kurz, was du anhand von THE CODE erkennst (Fakten vs. Geschichten, Gefühle, Fokus, Früchte), benenne höchstens eine Diskrepanz und stelle genau eine zentrale Frage. Höchstens 180 Wörter, keine Aufzählungsflut, keine Motivation.`;
  const opening = `Datum: ${date}\n\nMeine bisherige Voice-Session (Antworten aus dem Formular, ggf. mit auslösendem Journaleintrag):\n"""\n${context.trim() || "(noch leer)"}\n"""\n\n${task}`;
  const turns = [{ role: "user", parts: [{ text: opening }] }, ...history.map((t) => ({ role: t.role, parts: [{ text: t.text }] }))];
  // Beim STACK steht die Aufgabe am Ende, damit sie nach einem Gespräch nicht untergeht.
  if (mode === "stack" && history.length) turns.push({ role: "user", parts: [{ text: task }] });
  return turns;
}

function bump(byChannel, delta) {
  const c = byChannel[CHANNEL] || {};
  return { ...byChannel, [CHANNEL]: { used: Math.max(0, (c.used || 0) + delta), reserved: c.reserved || 0 } };
}

function refs(db, uid, now) {
  return {
    quotaRef: db.collection("smartLoggingQuotas").doc(uid).collection("days").doc(dayKey(now)),
    entitlementRef: db.collection("smartLoggingEntitlements").doc(uid),
    configRef: db.collection("smartLoggingConfig").doc("default"),
  };
}

// Einfach gehalten: Kontingent vorab belasten, nur zurückbuchen, wenn Gemini nachweislich nicht geantwortet hat.
async function charge(db, uid, now) {
  const { quotaRef, entitlementRef, configRef } = refs(db, uid, now);
  const day = dayKey(now);
  await db.runTransaction(async (tx) => {
    const [q, e, c] = await Promise.all([tx.get(quotaRef), tx.get(entitlementRef), tx.get(configRef)]);
    const { tier, limit } = quotaPolicy(e.data() || {}, c.data() || {}, now);
    const used = q.exists ? (q.get("used") || 0) : 0;
    const reserved = q.exists ? (q.get("reserved") || 0) : 0;
    if (used + reserved >= limit) throw new HttpsError("resource-exhausted", "voice_daily_quota_reached", { tier, day, limit });
    tx.set(quotaRef, { used: used + 1, reserved, day, tier, byChannel: bump(q.exists ? (q.get("byChannel") || {}) : {}, 1), updatedAt: new Date() }, { merge: true });
  });
  return quotaRef;
}

async function refund(db, quotaRef) {
  if (!quotaRef) return;
  await db.runTransaction(async (tx) => {
    const q = await tx.get(quotaRef);
    if (!q.exists) return;
    tx.set(quotaRef, { used: Math.max(0, (q.get("used") || 0) - 1), byChannel: bump(q.get("byChannel") || {}, -1), updatedAt: new Date() }, { merge: true });
  });
}

async function callGemini({ db, quotaRef, apiKey, fetchImpl, contents, maxOutputTokens, thinkingBudget = 512 }) {
  let response;
  try {
    response = await fetchImpl(`https://generativelanguage.googleapis.com/v1beta/models/${MODEL}:generateContent`, {
      method: "POST", headers: { "content-type": "application/json", "x-goog-api-key": apiKey },
      body: JSON.stringify({
        systemInstruction: { parts: [{ text: loadSystemPrompt() }] },
        contents,
        // 2.5 Flash zählt Denk-Tokens in maxOutputTokens: Denkbudget fest begrenzen, sonst drohen leere Antworten.
        generationConfig: { temperature: 0.6, maxOutputTokens: maxOutputTokens + thinkingBudget, thinkingConfig: { thinkingBudget } },
      }),
    });
  } catch (error) {
    await refund(db, quotaRef);
    throw error;
  }
  if (!response.ok) {
    await refund(db, quotaRef);
    throw new Error(`provider_http_${response.status}`);
  }
  const body = await response.json();
  const reply = body?.candidates?.[0]?.content?.parts?.map((p) => p.text || "").join("").trim();
  if (!reply) throw new Error("provider_empty_response");
  return { reply, usage: providerUsageFrom(body?.usageMetadata) };
}

async function reflect({ db, uid, data, apiKey, fetchImpl, now = new Date() }) {
  const input = validateInput(data);
  const own = await userKey(db, uid);
  if (input.mode === "ping") {
    if (!own) throw new HttpsError("failed-precondition", "voice_own_key_missing");
    const { reply } = await callGemini({ db, quotaRef: null, apiKey: own, fetchImpl, thinkingBudget: 0, maxOutputTokens: 16,
      contents: [{ role: "user", parts: [{ text: "Antworte nur mit: OK" }] }] });
    return { reply, mode: "ping", ownKey: true };
  }
  if (!own && !apiKey) throw new HttpsError("failed-precondition", "voice_provider_not_configured");
  const quotaRef = own ? null : await charge(db, uid, now);
  const { reply, usage } = await callGemini({ db, quotaRef, apiKey: own || apiKey, fetchImpl, contents: contentsFor(input), maxOutputTokens: input.mode === "stack" ? 4096 : 1024 });
  return { reply, mode: input.mode, usage, ownKey: !!own };
}

// ── Auto-Modus ─────────────────────────────────────────────────────────────

const countWords = (text) => (String(text || "").match(/[\p{L}\p{N}][\p{L}\p{N}'’-]*/gu) || []).length;
const textHash = (text) => createHash("sha256").update(String(text || "")).digest("hex").slice(0, 32);

function viennaParts(date) {
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: TIME_ZONE, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" })
    .formatToParts(date).map(({ type, value }) => [type, value]));
  return { y: +parts.year, m: +parts.month, d: +parts.day, h: +parts.hour, min: +parts.minute };
}

// Nächster Tages-Batch (21:30 Wien) ab `now`. Offset über Intl, damit Sommer-/Winterzeit stimmt.
function nextBatchAt(now) {
  const p = viennaParts(now);
  const at = (y, m, d) => {
    const guess = new Date(Date.UTC(y, m - 1, d, AUTO_BATCH_HOUR, 30));
    const g = viennaParts(guess);
    const offsetMin = (Date.UTC(g.y, g.m - 1, g.d, g.h, g.min) - guess.getTime()) / 60000;
    return new Date(guess.getTime() - offsetMin * 60000);
  };
  const today = at(p.y, p.m, p.d);
  if (today > now) return today;
  const t = new Date(Date.UTC(p.y, p.m - 1, p.d + 1));
  return at(t.getUTCFullYear(), t.getUTCMonth() + 1, t.getUTCDate());
}

const isVoiceOwn = (tags) => Array.isArray(tags) && tags.some((t) => ["voice", "voice-agent"].includes(String(t).replace(/^#/, "").toLowerCase()));

// Firestore-Trigger: merkt Einträge nur vor (kein Modellaufruf), damit Autosave-Schreiben nichts kosten.
async function queueFromJournalWrite({ db, uid, entryId, after, now = new Date() }) {
  const qRef = db.collection("voiceQueue").doc(`${uid}__${entryId}`);
  if (!after || isVoiceOwn(after.tags) || typeof after.text !== "string" || !after.text.trim()) {
    const existing = await qRef.get();
    if (existing.exists && existing.get("dueAt")) await qRef.set({ dueAt: null, status: "skipped", updatedAt: now }, { merge: true });
    return "skipped";
  }
  const settings = await db.collection("journal").doc(uid).collection("settings").doc("voice").get();
  if (!settings.exists || settings.get("auto") !== true) return "disabled";
  const hash = textHash(after.text);
  const existing = await qRef.get();
  if (existing.exists && existing.get("doneHash") === hash) return "unchanged";
  const words = countWords(after.text);
  const kind = words >= AUTO_WORDS ? "long" : "short";
  const dueAt = kind === "long" ? new Date(now.getTime() + AUTO_QUIET_MIN * 60000) : nextBatchAt(now);
  await qRef.set({ uid, entryId, date: after.date || null, words, hash, kind, dueAt, status: "pending", updatedAt: now }, { merge: true });
  return kind;
}

function autoContents(kind, entries) {
  const block = entries.map((e) => `### ${e.date || "ohne Datum"} (${e.words} Wörter)\n${e.text.trim()}`).join("\n\n");
  const task = kind === "long"
    ? "Das ist ein längerer Journaleintrag von mir. Spiegle ihn anhand von THE CODE (Fakten vs. Geschichten, Gefühle, Fokus, Früchte), benenne die primäre Domain und in welcher VOICE-Phase ich gerade stehe. Höchstens eine Diskrepanz, genau eine zentrale Frage. Sag am Ende in einem Satz, ob sich eine vollständige Voice-Session (STOP → STRIKE) lohnt. Höchstens 220 Wörter."
    : "Das sind meine kürzeren Journaleinträge seit der letzten Sammel-Analyse. Erkenne wiederkehrende Muster, Themen und Domains über die Einträge hinweg (nur was belegt ist), benenne die auffälligste Diskrepanz zwischen Absicht und Frucht und stelle genau eine zentrale Frage. Sag am Ende in einem Satz, ob sich eine Voice-Session lohnt. Höchstens 220 Wörter.";
  return [{ role: "user", parts: [{ text: `Journal:\n"""\n${block.slice(0, MAX_CONTEXT)}\n"""\n\n${task}` }] }];
}

// Geplanter Lauf: fällige Queue-Einträge je Nutzer abarbeiten.
async function runAutoQueue({ db, apiKey, fetchImpl, now = new Date(), log = console }) {
  const due = await db.collection("voiceQueue").where("dueAt", "<=", now).limit(200).get();
  const byUser = new Map();
  for (const doc of due.docs) {
    const d = doc.data();
    if (d.status !== "pending") continue;
    if (!byUser.has(d.uid)) byUser.set(d.uid, []);
    byUser.get(d.uid).push({ ref: doc.ref, ...d });
  }
  let processed = 0;
  for (const [uid, items] of byUser) {
    const journal = db.collection("fitness").doc(uid).collection("journal");
    const groups = [...items.filter((i) => i.kind === "long").map((i) => ["long", [i]]),
      ...(items.some((i) => i.kind === "short") ? [["short", items.filter((i) => i.kind === "short")]] : [])];
    for (const [kind, group] of groups) {
      const entries = [];
      for (const item of group) {
        const snap = await journal.doc(item.entryId).get();
        const data = snap.exists ? snap.data() : null;
        if (!data?.text?.trim() || isVoiceOwn(data.tags)) { await item.ref.set({ dueAt: null, status: "skipped", updatedAt: now }, { merge: true }); continue; }
        entries.push({ item, id: item.entryId, date: data.date || item.date, text: data.text, words: countWords(data.text), hash: textHash(data.text) });
      }
      if (!entries.length) continue;
      entries.sort((a, b) => String(a.date).localeCompare(String(b.date)));
      const own = await userKey(db, uid);
      if (!own && !apiKey) break;
      let quotaRef = null;
      if (!own) try { quotaRef = await charge(db, uid, now); } catch (error) {
        log.info?.(`voice auto: ${uid} ${error.message}`);
        break; // Kontingent leer: Rest bleibt pending für den nächsten Lauf
      }
      try {
        const { reply, usage } = await callGemini({ db, quotaRef, apiKey: own || apiKey, fetchImpl, contents: autoContents(kind, entries), maxOutputTokens: 1024 });
        await db.collection("journal").doc(uid).collection("voiceReflections").add({
          kind, reply, sourceIds: entries.map((e) => e.id), sourceDates: [...new Set(entries.map((e) => e.date).filter(Boolean))],
          words: entries.reduce((n, e) => n + e.words, 0), model: MODEL, usage, ownKey: !!own, createdAt: now, read: false,
        });
        for (const e of entries) await e.item.ref.set({ dueAt: null, status: "done", doneHash: e.hash, updatedAt: now }, { merge: true });
        processed += 1;
      } catch (error) {
        log.error?.(`voice auto failed for ${uid}`, error);
      }
    }
  }
  return { processed };
}

module.exports = { reflect, userKey, validateInput, contentsFor, loadSystemPrompt, countWords, nextBatchAt, queueFromJournalWrite, runAutoQueue, AUTO_WORDS };
