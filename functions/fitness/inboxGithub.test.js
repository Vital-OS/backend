const test = require("node:test");
const assert = require("node:assert/strict");
const g = require("./inboxGithub.js");

function fake(routes) {
  const calls = [];
  const fetchImpl = async (url, opts) => {
    calls.push({ url, method: opts.method, body: opts.body && JSON.parse(opts.body) });
    const key = `${opts.method} ${url.split("/repos/nimmsel23/fitness/")[1]}`;
    const r = routes[key];
    if (!r) return { ok: false, status: 404, json: async () => ({}) };
    return { ok: (r.status || 200) < 400, status: r.status || 200, json: async () => r.json };
  };
  return { client: g.createClient({ token: "t", fetchImpl }), calls };
}

test("Pfad nur inbox/*.yml", () => {
  assert.equal(g.validPath("inbox/inbox_dips.yml"), "inbox/inbox_dips.yml");
  for (const bad of ["../x.yml", "exercises/a.yml", "inbox/a/b.yml", "inbox/a.txt", null]) {
    assert.throws(() => g.validPath(bad), /Ungültiger/);
  }
});

test("Befehle: Whitelist, einzeilig", () => {
  assert.equal(g.buildCommand("approve"), "/approve");
  assert.equal(g.buildCommand("reenrich", "mehr\nGriff"), "/reenrich mehr Griff");
  assert.throws(() => g.buildCommand("merge"), /Unbekannter/);
});

test("YAML: ungültig oder leer wird abgelehnt", () => {
  assert.throws(() => g.validateYaml("a: [1"), /YAML ungültig/);
  assert.throws(() => g.validateYaml("  "), /Leerer/);
  assert.throws(() => g.validateYaml("- 1"), /Objekt/);
  assert.deepEqual(g.validateYaml("a: 1"), { a: 1 });
});

test("read dekodiert Base64 samt sha", async () => {
  const { client } = fake({ "GET contents/inbox/a.yml?ref=main": { json: { sha: "s1", content: Buffer.from("a: 1").toString("base64") } } });
  assert.deepEqual(await g.handle(client, { action: "read", path: "inbox/a.yml" }), { path: "inbox/a.yml", sha: "s1", content: "a: 1" });
});

test("write committet nur gültiges YAML mit sha; Konflikt → aborted", async () => {
  const { client, calls } = fake({ "PUT contents/inbox/a.yml": { json: { content: { sha: "s2" } } } });
  const out = await g.handle(client, { action: "write", path: "inbox/a.yml", content: "a: 2", sha: "s1" });
  assert.equal(out.sha, "s2");
  assert.equal(Buffer.from(calls[0].body.content, "base64").toString(), "a: 2");
  assert.equal(calls[0].body.sha, "s1");
  await assert.rejects(g.handle(client, { action: "write", path: "inbox/a.yml", content: "a: [", sha: "s1" }), /YAML/);
  const bad = fake({ "PUT contents/inbox/a.yml": { status: 409, json: {} } });
  await assert.rejects(g.handle(bad.client, { action: "write", path: "inbox/a.yml", content: "a: 2", sha: "s1" }), (e) => e.code === "aborted");
});

test("command kommentiert nur auf offene Inbox-Issues", async () => {
  const ok = fake({
    "GET issues/7": { json: { state: "open", labels: [{ name: "inbox" }] } },
    "POST issues/7/comments": { json: {} },
  });
  assert.equal((await g.handle(ok.client, { action: "command", issue: 7, command: "approve" })).command, "/approve");
  assert.equal(ok.calls[1].body.body, "/approve");
  const pr = fake({ "GET issues/8": { json: { state: "open", pull_request: {}, labels: [{ name: "inbox" }] } } });
  await assert.rejects(g.handle(pr.client, { action: "command", issue: 8, command: "approve" }), /Kein offenes/);
});

test("ohne Token kein Client", () => assert.throws(() => g.createClient({}), /Token/));
