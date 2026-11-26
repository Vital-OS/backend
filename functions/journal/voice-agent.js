// VOICE-GPT: Reflexionspartner hinter dem Voice-Modul (journal-dev, #voice).
// Systemprompt = voice-gpt.md (wörtlich). Zählt gegen dasselbe Tages-KI-Kontingent
// wie der Smart Logger (Kanal "voice"). Gespräche werden serverseitig nicht gespeichert.
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { HttpsError } = require("firebase-functions/v1/https");
const { dayKey, quotaPolicy, providerUsageFrom } = require("./smart-log");

const MODEL = "gemini-2.5-flash";
const CHANNEL = "voice";
const STAGES = new Set(["stop", "submit", "struggle", "strike"]);
const MAX_CONTEXT = 16000;
const MAX_TURN = 4000;
const MAX_TURNS = 30;
let systemPrompt = null;
const loadSystemPrompt = () => (systemPrompt ??= readFileSync(join(__dirname, "voice-gpt.md"), "utf8"));

function validateInput(data) {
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

async function reflect({ db, uid, data, apiKey, fetchImpl, now = new Date() }) {
  const input = validateInput(data);
  if (!apiKey) throw new HttpsError("failed-precondition", "voice_provider_not_configured");
  const day = dayKey(now);
  const quotaRef = db.collection("smartLoggingQuotas").doc(uid).collection("days").doc(day);
  const entitlementRef = db.collection("smartLoggingEntitlements").doc(uid);
  const configRef = db.collection("smartLoggingConfig").doc("default");

  // Einfach gehalten: Kontingent vorab belasten, nur zurückbuchen, wenn Gemini nachweislich nicht geantwortet hat.
  await db.runTransaction(async (tx) => {
    const [q, e, c] = await Promise.all([tx.get(quotaRef), tx.get(entitlementRef), tx.get(configRef)]);
    const { tier, limit } = quotaPolicy(e.data() || {}, c.data() || {}, now);
    const used = q.exists ? (q.get("used") || 0) : 0;
    const reserved = q.exists ? (q.get("reserved") || 0) : 0;
    if (used + reserved >= limit) throw new HttpsError("resource-exhausted", "voice_daily_quota_reached", { tier, day, limit });
    tx.set(quotaRef, { used: used + 1, reserved, day, tier, byChannel: bump(q.exists ? (q.get("byChannel") || {}) : {}, 1), updatedAt: new Date() }, { merge: true });
  });

  let response;
  try {
    response = await fetchImpl(`https://generativelanguage.googleapis.com/v1beta/models/${MODEL}:generateContent`, {
      method: "POST", headers: { "content-type": "application/json", "x-goog-api-key": apiKey },
      body: JSON.stringify({
        systemInstruction: { parts: [{ text: loadSystemPrompt() }] },
        contents: contentsFor(input),
        generationConfig: { temperature: 0.6, maxOutputTokens: input.mode === "stack" ? 4096 : 1024 },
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
  return { reply, mode: input.mode, usage: providerUsageFrom(body?.usageMetadata) };
}

async function refund(db, quotaRef) {
  await db.runTransaction(async (tx) => {
    const q = await tx.get(quotaRef);
    if (!q.exists) return;
    tx.set(quotaRef, { used: Math.max(0, (q.get("used") || 0) - 1), byChannel: bump(q.get("byChannel") || {}, -1), updatedAt: new Date() }, { merge: true });
  });
}

module.exports = { reflect, validateInput, contentsFor, loadSystemPrompt };
