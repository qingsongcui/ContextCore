#!/usr/bin/env node
// Forward MCP stdio JSON-RPC to the local Senrelay HTTP MCP endpoint (127.0.0.1:8420/mcp/).
// The bearer token comes from CONTEXTCORE_MCP_TOKEN, or else from the 0600 credential
// file the Senrelay app writes when an Agent is connected. It is re-read on each request,
// so connecting the app after the client starts works without a restart.
import { readFileSync } from 'node:fs';
import { homedir } from 'node:os';
import readline from 'node:readline';

const INSTALL_HINT = 'Install Senrelay from https://senrelay.com/ (or `brew install --cask qingsongcui/tap/senrelay`) and keep it running.';
const CONNECT_HINT = 'Open Senrelay -> Agent Management -> Claude Code -> Connect, or enter a Bearer token in this extension\'s settings.';

function configured(name) {
  const value = (process.env[name] || '').trim();
  // Unfilled optional user_config values may arrive as a literal ${...} placeholder.
  return value && !value.startsWith('${') ? value : '';
}

const endpoint = configured('CONTEXTCORE_MCP_URL') || 'http://127.0.0.1:8420/mcp/';
const tokenFile = (configured('CONTEXTCORE_TOKEN_FILE') || '~/.contextcore/credentials/claude-code.token')
  .replace(/^~(?=\/)/, homedir());
let sessionId = null;

function bearerToken() {
  const explicit = configured('CONTEXTCORE_MCP_TOKEN').replace(/^Bearer\s+/i, '');
  if (explicit) return explicit;
  try {
    return readFileSync(tokenFile, 'utf8').trim();
  } catch {
    return '';
  }
}

function reply(id, code, message) {
  process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id: id ?? null, error: { code, message } }) + '\n');
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
let queue = Promise.resolve();
rl.on('line', (line) => {
  const trimmed = line.trim();
  if (!trimmed) return;
  queue = queue.then(() => forwardMessage(trimmed)).catch((err) => {
    process.stderr.write(`[senrelay-mcpb] Unexpected bridge error: ${err.message}\n`);
  });
});

async function forwardMessage(rawJson) {
  let parsed;
  try {
    parsed = JSON.parse(rawJson);
  } catch {
    reply(null, -32700, 'Invalid JSON on stdin; provide a valid JSON-RPC 2.0 object.');
    return;
  }

  const isNotification = parsed && !Array.isArray(parsed) && !Object.prototype.hasOwnProperty.call(parsed, 'id');
  const headers = {
    'Content-Type': 'application/json',
    'Accept': 'application/json, text/event-stream',
  };
  const token = bearerToken();
  if (token) headers['Authorization'] = `Bearer ${token}`;
  if (sessionId) headers['Mcp-Session-Id'] = sessionId;

  try {
    const res = await fetch(endpoint, { method: 'POST', headers, body: rawJson });
    const nextSession = res.headers.get('mcp-session-id');
    if (nextSession) sessionId = nextSession;

    if (res.status === 202 || res.status === 204 || isNotification) {
      await res.text().catch(() => '');
      return;
    }

    const contentType = (res.headers.get('content-type') || '').toLowerCase();
    const bodyText = await res.text();
    if (res.status === 401 || res.status === 403) {
      const source = token ? `the token from ${configured('CONTEXTCORE_MCP_TOKEN') ? 'settings' : tokenFile}` : `no token (${tokenFile} not found)`;
      reply(parsed.id, -32001, `Senrelay rejected ${source} (HTTP ${res.status}). ${CONNECT_HINT}`);
      return;
    }
    if (!res.ok) {
      reply(parsed.id, -32002, `Senrelay MCP endpoint ${endpoint} returned HTTP ${res.status}. Make sure Senrelay.app is running (macOS 14+, Apple Silicon).`);
      return;
    }

    if (contentType.includes('text/event-stream')) {
      for (const block of bodyText.split(/\r?\n\r?\n/)) {
        const data = block.split(/\r?\n/).filter((l) => l.startsWith('data:')).map((l) => l.slice(5).trimStart());
        const joined = data.join('\n').trim();
        if (joined) process.stdout.write(JSON.stringify(JSON.parse(joined)) + '\n');
      }
    } else if (bodyText.trim()) {
      process.stdout.write(JSON.stringify(JSON.parse(bodyText)) + '\n');
    }
  } catch (err) {
    if (!isNotification) reply(parsed?.id, -32000, `Cannot reach Senrelay at ${endpoint}: ${err.message}. ${INSTALL_HINT}`);
  }
}
