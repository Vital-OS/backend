import assert from "node:assert/strict";
import { test } from "node:test";
import { normalizeMeal } from "../src/server/services/nutrition-catalog.mjs";

// Der Katalog-Sync normalisiert jeden Eintrag; Felder, die hier fehlen, gehen beim Sync verloren.
test("official (Ja/Nein) und barcode überstehen die Normalisierung", () => {
  const item = normalizeMeal({ name: "Tortelloni", kcal: 995, official: true, barcode: "9100000104102" });
  assert.equal(item.official, true);
  assert.equal(item.barcode, "9100000104102");
});

test("official ist strikt Ja/Nein: alles außer true bedeutet nein", () => {
  for (const value of [undefined, null, false, "true", 1, "yes"]) {
    assert.equal(normalizeMeal({ name: "X", kcal: 1, official: value }).official, false);
  }
  assert.equal(normalizeMeal({ name: "X", kcal: 1 }).barcode, null);
});
