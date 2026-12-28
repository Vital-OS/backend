import http from "http";
import { WGER_API_URL, WGER_API_TOKEN, OFF_SEARCH_URL, OFF_PRODUCT_URL } from "../../shared/config/constants.mjs";

// Reihenfolge: Barcode (OFF) -> OFF-Volltext -> wger. wger läuft lokal meist
// nicht (Idle-Timer stoppt den Stack); es kommt deshalb nur noch als Fallback,
// wenn OFF nichts liefert, damit kein Timeout jede Suche bremst.

const OFF_TIMEOUT_MS = 6000;
const OFF_FIELDS = "code,product_name,brands,quantity,countries_tags,nutriments";
const USER_AGENT = "VitalOS-Fuel/2.0 (https://github.com/Vital-OS)";
const STOPWORDS = new Set(["mit", "und", "von", "der", "die", "das", "dem", "den", "ein", "eine", "in", "im", "an", "auf", "aus", "zum", "zur", "the", "and", "with", "of"]);

export function normalizeText(s) {
  return String(s || "")
    .toLowerCase()
    .replace(/[äöüß]/g, (c) => ({ ä: "ae", ö: "oe", ü: "ue", ß: "ss" }[c]))
    .replace(/[^a-z0-9\s]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

export function queryTokens(text) {
  return normalizeText(text)
    .split(" ")
    .filter((t) => t.length >= 3 && !STOPWORDS.has(t));
}

// Anteil der Suchwörter, die in Name+Marke eines Treffers vorkommen
// (Präfix-Match, damit "rindfleisch" zu "rindfleischfuellung" passt).
export function overlapScore(queryText, hitText) {
  const q = [...new Set(queryTokens(queryText))];
  if (!q.length) return 0;
  const h = normalizeText(hitText).split(" ").filter(Boolean);
  const matched = q.filter((t) => h.some((w) => w.startsWith(t) || (w.length >= 4 && t.startsWith(w))));
  return matched.length / q.length;
}

function cleanBrand(brands) {
  const list = Array.isArray(brands) ? brands : String(brands || "").split(",");
  return list
    .map((b) => String(b).trim().replace(/^[a-z]{2}:/, ""))
    .filter(Boolean)
    .join(", ");
}

const round1 = (n) => Math.round((Number(n) || 0) * 10) / 10;

function mapOffProduct(p, src) {
  const n = p?.nutriments || {};
  const name = (p?.product_name || "").trim();
  if (!name || n["energy-kcal_100g"] == null) return null;
  return {
    name,
    brand: cleanBrand(p.brands),
    quantity: p.quantity || "",
    kcal: round1(n["energy-kcal_100g"]),
    kh: round1(n.carbohydrates_100g),
    fett: round1(n.fat_100g),
    ew: round1(n.proteins_100g),
    barcode: p.code || "",
    countries: p.countries_tags || [],
    _src: src,
  };
}

async function fetchJson(url, timeoutMs = OFF_TIMEOUT_MS) {
  try {
    const res = await fetch(url, {
      headers: { "User-Agent": USER_AGENT, Accept: "application/json" },
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (!res.ok) return null;
    // OFF antwortet bei Sperren mit HTML statt JSON: das ist kein Treffer.
    if (!(res.headers.get("content-type") || "").includes("json")) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function searchByBarcode(barcode) {
  const url = `${OFF_PRODUCT_URL}/${encodeURIComponent(barcode)}?fields=${OFF_FIELDS}`;
  const data = await fetchJson(url);
  if (!data || data.status !== 1 || !data.product) return [];
  const item = mapOffProduct(data.product, "off_barcode");
  return item ? [item] : [];
}

async function offQuery(q, pageSize) {
  const url = `${OFF_SEARCH_URL}?q=${encodeURIComponent(q)}&page_size=${pageSize}&fields=${OFF_FIELDS}`;
  const data = await fetchJson(url);
  return Array.isArray(data?.hits) ? data.hits : [];
}

// Die OFF-Suche verlangt alle Wörter als ganze Wörter ("tortelloni rind" findet
// nichts, "tortelloni rindfleisch" schon). Deshalb erst die volle Anfrage, dann
// die längsten Einzelwörter, danach alle Treffer nach Wortüberlappung ordnen.
export async function searchOFF(query, limit = 20) {
  const tokens = [...new Set(queryTokens(query))].sort((a, b) => b.length - a.length);
  const variants = [...new Set([String(query).trim(), ...tokens.slice(0, 3)])].filter(Boolean);
  const seen = new Map();

  for (const [i, variant] of variants.entries()) {
    const hits = await offQuery(variant, 50);
    for (const h of hits) {
      if (h.code && !seen.has(h.code)) seen.set(h.code, h);
    }
    // Liefert die volle Anfrage schon genug Treffer, nicht weiter fragen.
    if (i === 0 && seen.size >= limit) break;
  }

  const results = [];
  for (const h of seen.values()) {
    const item = mapOffProduct(h, "off");
    if (!item) continue;
    const score = overlapScore(query, `${item.name} ${item.brand}`);
    if (score <= 0) continue;
    const atBonus = item.countries.includes("en:austria") ? 0.05 : 0;
    results.push({ ...item, _score: Math.round((score + atBonus) * 100) / 100 });
  }
  results.sort((a, b) => b._score - a._score);
  return results.slice(0, limit);
}

async function searchWger(query, limit) {
  return new Promise((resolve) => {
    const url = `${WGER_API_URL}/ingredient/?format=json&limit=${limit}&name__search=${encodeURIComponent(query)}`;
    const req = http.get(url, { headers: { Authorization: `Token ${WGER_API_TOKEN}` } }, (r) => {
      let raw = "";
      r.on("data", (c) => (raw += c));
      r.on("end", () => {
        try {
          const data = JSON.parse(raw);
          resolve(
            (data.results || [])
              .filter((i) => i.name && i.energy != null)
              .map((i) => ({
                name: i.name.trim(),
                brand: i.brand || "",
                kcal: round1(i.energy),
                kh: round1(parseFloat(i.carbohydrates)),
                fett: round1(parseFloat(i.fat)),
                ew: round1(parseFloat(i.protein)),
                _src: "wger",
              }))
          );
        } catch {
          resolve([]);
        }
      });
    });
    req.on("error", () => resolve([]));
    req.setTimeout(3000, () => { req.destroy(); resolve([]); });
  });
}

export async function searchNutrition(query, limit = 20) {
  if (/^\d{8,14}$/.test(query)) {
    const barcodeResults = await searchByBarcode(query);
    if (barcodeResults.length > 0) return barcodeResults;
  }

  const offResults = await searchOFF(query, limit);
  if (offResults.length > 0) return offResults;

  return searchWger(query, limit);
}
