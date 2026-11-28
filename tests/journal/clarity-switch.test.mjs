import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
const { validateInput, validateResult, promptFor } = createRequire(import.meta.url)('../../functions/journal/smart-log.js');
const input = { request_id: 'clarity_request_12345', text: 'Ich halte mich für gescheitert. Ich bin traurig. Morgen rufe ich Anna an.', date: '2026-11-28', habits: [], tags: [], framework: 'clarity-switch-v1' };
const output = { clarity: { truth: 'Du beschreibst dich als gescheitert; die Bewertung ist eine Interpretation.', light: 'Du benennst Traurigkeit.', way: 'Morgen Anna anrufen.', question: 'Welche Beobachtung liegt deiner Bewertung zugrunde?' }, journal_entry: 'Traurigkeit und ein nächster Schritt.', meals: [], water_ml: 0, habits_done: [], fitness_sessions: [], relax_sessions: [], planner_tasks: [] };
test('Clarity protocol validates short reflections separately from tracker actions', () => {
  const request = validateInput(input);
  const result = validateResult(output, request);
  assert.deepEqual(result.clarity, output.clarity);
  assert.equal(Object.hasOwn(result, 'daily_deposits'), false);
  assert.deepEqual(result.planner_tasks, []);
  const prompt = promptFor(request);
  assert.match(prompt, /Truth → Light → The Way/);
  assert.match(prompt, /nicht in planner_tasks/);
  assert.match(prompt, /keine Diagnosen/);
});
test('legacy callers stay on their existing schema and invalid Clarity fails closed', () => {
  const legacy = validateInput({ ...input, framework: undefined });
  const { clarity, ...plain } = output;
  assert.equal(Object.hasOwn(validateResult(plain, legacy), 'clarity'), false);
  assert.throws(() => validateResult(output, legacy), /unexpected_clarity/);
  assert.throws(() => validateInput({ ...input, framework: 'invented' }));
  assert.throws(() => validateResult({ ...output, clarity: { ...clarity, light: 1 } }, validateInput(input)), /clarity_light/);
  assert.throws(() => validateResult({ ...output, clarity: { ...clarity, extra: 'x' } }, validateInput(input)), /schema_clarity/);
});
