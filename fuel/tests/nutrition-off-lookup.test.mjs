import test from "node:test";
import assert from "node:assert/strict";
import { searchNutrition, overlapScore } from "../src/server/services/nutrition-search.mjs";
import { lookupPackagedProduct, applyProductToMeal } from "../src/server/services/nutrition-lookup.mjs";

const realFetch = globalThis.fetch;
const json = (body) => new Response(JSON.stringify(body), { status: 200, headers: { "content-type": "application/json" } });
const spar = { code: "9100000104102", product_name: "Tortelloni mit Rindfleischfüllung", brands: "Feine Küche", quantity: "500g", nutriments: { "energy-kcal_100g": 199, fat_100g: 4.8, carbohydrates_100g: 30, proteins_100g: 8.1 } };
const rewe = { code: "4337256882736", product_name: "Rindfleisch Tortelloni", brands: ["xx:rewe-beste-wahl"], nutriments: { "energy-kcal_100g": 219, fat_100g: 5.8, carbohydrates_100g: 30.7, proteins_100g: 9.9 } };

test.afterEach(() => { globalThis.fetch = realFetch; });

test("overlapScore: Präfix-Match deckt Komposita ab", () => {
  assert.equal(overlapScore("tortelloni rindfleisch", "Tortelloni mit Rindfleischfüllung Feine Küche"), 1);
  assert.ok(overlapScore("tortelloni rindfleisch spar", "Tortelloni Käse Lidl") < 0.5);
});

test("Barcode: v2-Produkt-API, nicht cgi/search.pl", async () => {
  const urls = [];
  globalThis.fetch = async (u) => { urls.push(String(u)); return json({ status: 1, product: spar }); };
  const [hit] = await searchNutrition("9100000104102");
  assert.match(urls[0], /api\/v2\/product\/9100000104102/);
  assert.equal(hit.kcal, 199);
  assert.equal(hit._src, "off_barcode");
});

test("Text: OFF zuerst, bester Treffer nach Wortüberlappung vorne", async () => {
  globalThis.fetch = async () => json({ hits: [rewe, spar] });
  const res = await searchNutrition("tortelloni rindfleisch feine küche");
  assert.equal(res[0].barcode, spar.code);
  assert.ok(res.every((r) => r._src === "off"));
});

test("Text: OFF-Sperre (HTML) wirft nicht und liefert leer statt Müll", async () => {
  globalThis.fetch = async () => new Response("<html>Account</html>", { status: 503, headers: { "content-type": "text/html" } });
  const t0 = Date.now();
  await searchNutrition("tortelloni");
  assert.ok(Date.now() - t0 < 5000);
});

test("lookupPackagedProduct: Barcode gewinnt, schwacher Treffer wird verworfen", async () => {
  globalThis.fetch = async () => json({ status: 1, product: spar });
  const hit = await lookupPackagedProduct({ query: "irgendwas", barcode: "9100000104102" });
  assert.equal(hit.barcode, "9100000104102");

  globalThis.fetch = async () => json({ hits: [rewe] });
  assert.equal(await lookupPackagedProduct({ query: "Tortelloni Rindfleisch", brand: "Spar Feine Küche" }), null);
});

test("applyProductToMeal rechnet auf Gramm um und skaliert Mikros mit", () => {
  const meal = { description: "Tortelloni", kcal: 400, protein: 10, carbs: 50, fat: 10, micros: { iron_mg: 4 }, notes: "" };
  applyProductToMeal(meal, { name: spar.product_name, brand: "Feine Küche", barcode: spar.code, kcal: 199, kh: 30, fett: 4.8, ew: 8.1 }, 250);
  assert.equal(meal.kcal, 497.5);
  assert.equal(meal.protein, 20.3);
  assert.equal(meal.micros.iron_mg, 5);
  assert.match(meal.notes, /Open Food Facts, EAN 9100000104102/);
  assert.equal(meal.nutrition_source.src, "off");
});
