# Clarity Switch protocol

`analyzeSmartLog` accepts optional `framework: "clarity-switch-v1"`. Calls without
it retain the existing response shape. The request fingerprint includes the
framework so cached legacy results cannot silently satisfy Clarity requests.

The response adds `clarity: { truth, light, way, question }` instead of
`daily_deposits`. Every field is a string of at most 500 characters. Truth mirrors
the reported story and distinguishes observation from interpretation; Light mirrors
explicitly stated feelings/needs; The Way offers at most one small next step.
Question is at most one useful follow-up. Missing inner states remain unknown.
Suggested steps are not evidence of completed activities or confirmed intentions.
They must never automatically become tracker actions or calendar events.

Based on Elliott Hulse, *The Clarity Switch*, chapter 5 (Truth, Light, The Way),
and the accompanying *Clarity Coach GPT* guide. Local source documents are under
`~/Dokumente/Clarity_Switch/`. This is an app adaptation, not a reproduction of the
books or a diagnostic/faith assessment. UI-mode mapping is decided in the product.

Quota, authentication, per-user storage, request replay and tracker validation
remain unchanged. Legacy historical journal data is not migrated or deleted.

Checks: `node --test tests/journal/clarity-switch.test.mjs`.
