import { searchByBarcode, searchOFF, overlapScore } from "./nutrition-search.mjs";

// Mindest-Wortüberlappung zwischen Suchtext (Produkt + Marke) und OFF-Treffer.
// Darunter lieber keinen Treffer als ein falsches Produkt.
const MIN_SCORE = 0.7;

// Sucht ein verpacktes Produkt in OFF (Barcode zuerst, dann Name+Marke) und
// liefert Werte pro 100 g oder null. Wirft nie: Netzfehler = kein Treffer.
export async function lookupPackagedProduct({ query = "", brand = "", barcode = "" } = {}) {
  try {
    const code = String(barcode || "").replace(/\s+/g, "");
    if (/^\d{8,14}$/.test(code)) {
      const [hit] = await searchByBarcode(code);
      if (hit) return { ...hit, _score: 1 };
    }

    const text = `${query} ${brand}`.trim();
    if (!text) return null;
    const hits = await searchOFF(text, 10);
    const best = hits.find((h) => overlapScore(text, `${h.name} ${h.brand}`) >= MIN_SCORE);
    return best || null;
  } catch {
    return null;
  }
}

const round1 = (n) => Math.round(n * 10) / 10;

// Rechnet 100-g-Werte auf die gegessene Menge um. Mikros stammen aus der
// Gemini-Schätzung der ursprünglichen Menge und werden mit dem kcal-Verhältnis
// mitskaliert, damit sie nicht zur korrigierten Portion im Widerspruch stehen.
export function applyProductToMeal(meal, product, grams) {
  const g = Number(grams) > 0 ? Number(grams) : 100;
  const factor = g / 100;
  const oldKcal = Number(meal.kcal) || 0;
  const newKcal = round1(product.kcal * factor);

  meal.kcal = newKcal;
  meal.protein = round1(product.ew * factor);
  meal.carbs = round1(product.kh * factor);
  meal.fat = round1(product.fett * factor);

  if (meal.micros && typeof meal.micros === "object" && oldKcal > 0 && newKcal > 0) {
    const ratio = newKcal / oldKcal;
    for (const [k, v] of Object.entries(meal.micros)) {
      if (typeof v === "number") meal.micros[k] = round1(v * ratio);
    }
  }

  const source = product.barcode ? `Open Food Facts, EAN ${product.barcode}` : "Open Food Facts";
  meal.notes = [meal.notes, `Werte aus ${source}: ${product.name}${product.brand ? ` (${product.brand})` : ""}, ${g} g × ${product.kcal} kcal/100 g`]
    .filter(Boolean)
    .join(" | ");
  meal.nutrition_source = { src: "off", barcode: product.barcode || null, grams: g };
  return meal;
}

export function markEstimated(meal) {
  meal.notes = [meal.notes, "Geschätzt (KI), kein Produkttreffer in Open Food Facts"].filter(Boolean).join(" | ");
  meal.nutrition_source = { src: "gemini-estimate" };
  return meal;
}
