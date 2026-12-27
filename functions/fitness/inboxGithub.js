// Proxy zwischen Coach-App und dem KB-Repo (Übungs-Inbox auf GitHub).
// Der GitHub-Token bleibt im Secret; die App sendet nur Anfragen, die hier
// geprüft werden: nur Coach, nur `inbox/*.yml`, nur freigegebene Befehle.
const yaml = require("js-yaml");

const REPO = "nimmsel23/fitness";
const BRANCH = "main";
const PATH_RE = /^inbox\/[A-Za-z0-9_-]+\.ya?ml$/;
const COMMANDS = new Set(["approve", "reenrich", "reject", "name", "unlink", "link"]);
const MAX_YAML_BYTES = 100_000;

class InboxError extends Error {
  constructor(code, message) {
    super(message || code);
    this.code = code;
  }
}

function validPath(path) {
  if (typeof path !== "string" || !PATH_RE.test(path)) throw new InboxError("invalid-argument", "Ungültiger Draft-Pfad.");
  return path;
}

function validIssue(value) {
  const n = Number(value);
  if (!Number.isInteger(n) || n < 1) throw new InboxError("invalid-argument", "Ungültige Issue-Nummer.");
  return n;
}

/** `/befehl text` – nur Zeilenanfang-Befehle der Whitelist, einzeilig. */
function buildCommand(command, text = "") {
  if (!COMMANDS.has(command)) throw new InboxError("invalid-argument", "Unbekannter Befehl.");
  const arg = String(text || "").replace(/[\r\n]+/g, " ").trim().slice(0, 500);
  return arg ? `/${command} ${arg}` : `/${command}`;
}

/** YAML muss parsen und ein Objekt sein; sonst wird nichts committet. */
function validateYaml(content) {
  if (typeof content !== "string" || !content.trim()) throw new InboxError("invalid-argument", "Leerer Draft.");
  if (Buffer.byteLength(content) > MAX_YAML_BYTES) throw new InboxError("invalid-argument", "Draft zu groß.");
  let doc;
  try {
    doc = yaml.load(content);
  } catch (e) {
    throw new InboxError("invalid-argument", `YAML ungültig: ${String(e.message).split("\n")[0]}`);
  }
  if (!doc || typeof doc !== "object" || Array.isArray(doc)) throw new InboxError("invalid-argument", "Draft muss ein Objekt sein.");
  return doc;
}

function createClient({ token, fetchImpl = fetch }) {
  if (!token) throw new InboxError("failed-precondition", "GitHub-Token fehlt.");
  const call = async (method, url, body) => {
    const res = await fetchImpl(`https://api.github.com/repos/${REPO}/${url}`, {
      method,
      headers: {
        Accept: "application/vnd.github+json",
        Authorization: `Bearer ${token}`,
        "User-Agent": "coach-inbox",
        ...(body ? { "Content-Type": "application/json" } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (res.status === 404) throw new InboxError("not-found", "Nicht gefunden.");
    if (res.status === 409 || res.status === 422) throw new InboxError("aborted", "Der Draft wurde zwischenzeitlich geändert.");
    if (!res.ok) throw new InboxError("unavailable", `GitHub ${res.status}`);
    return res.json();
  };
  return { call };
}

async function readDraft(client, path) {
  validPath(path);
  const file = await client.call("GET", `contents/${path}?ref=${BRANCH}`);
  return { path, sha: file.sha, content: Buffer.from(file.content, "base64").toString("utf8") };
}

async function writeDraft(client, { path, content, sha, message }) {
  validPath(path);
  validateYaml(content);
  if (typeof sha !== "string" || !sha) throw new InboxError("invalid-argument", "sha fehlt.");
  const res = await client.call("PUT", `contents/${path}`, {
    message: String(message || `Coach: ${path} bearbeitet`).slice(0, 200),
    content: Buffer.from(content, "utf8").toString("base64"),
    sha,
    branch: BRANCH,
  });
  return { path, sha: res.content?.sha };
}

async function sendCommand(client, { issue, command, text }) {
  const number = validIssue(issue);
  const body = buildCommand(command, text);
  const found = await client.call("GET", `issues/${number}`);
  if (found.pull_request || found.state !== "open" || !(found.labels || []).some((l) => l.name === "inbox")) {
    throw new InboxError("failed-precondition", "Kein offenes Inbox-Issue.");
  }
  await client.call("POST", `issues/${number}/comments`, { body });
  return { issue: number, command: body };
}

/** Einstieg: { action: read|write|command, ... } */
async function handle(client, data) {
  switch (data?.action) {
    case "read": return readDraft(client, data.path);
    case "write": return writeDraft(client, data);
    case "command": return sendCommand(client, data);
    default: throw new InboxError("invalid-argument", "Unbekannte Aktion.");
  }
}

module.exports = {
  InboxError, validPath, buildCommand, validateYaml, createClient, readDraft, writeDraft, sendCommand, handle,
};
