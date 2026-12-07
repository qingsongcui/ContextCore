# Senrelay for Claude Code

Senrelay gives Claude Code a local working memory that it shares with Codex, Cursor, OpenCode, OMP and Antigravity. Decisions, task progress and lessons are stored on your Mac, and a `/contextcore` command lets Claude Code pick up a conversation that started in another coding agent.

This plugin is the Claude Code side only. It needs the free **Senrelay macOS app** (macOS 14+, Apple Silicon) installed and running: <https://senrelay.com/> or `brew install --cask qingsongcui/tap/senrelay`. Without the app the plugin stays silent and its tools report that Senrelay is not reachable. It works in Claude Code only, not in claude.ai or the Claude desktop chat.

## Setup

1. Install and open Senrelay.
2. In Claude Code: `/plugin marketplace add qingsongcui/ContextCore`, then `/plugin install senrelay@senrelay`.
3. In Senrelay → Agent Management → Claude Code, choose **Connect**. The app sees the plugin and only creates an access token; it does not edit your Claude Code settings.

## What the plugin runs, reads and sends

Everything stays on your Mac. The plugin makes no internet requests and has no telemetry.

| Part | What it does |
| --- | --- |
| MCP server `contextcore` | HTTP MCP server at `http://127.0.0.1:8420/mcp/` (loopback only, served by the Senrelay app). The address is the `mcp_url` plugin option. Tools: read/search/save working memory, task progress, handoffs and conversation relay. |
| `scripts/mcp-headers.sh` | Reads the access token the app writes to `~/.contextcore/credentials/claude-code.token` (mode 0600) and passes it as an `Authorization: Bearer` header to the loopback server above. The token is never sent anywhere else. |
| `hooks/hooks.json` → `scripts/hook.sh` | On SessionStart, UserPromptSubmit and Stop it runs `/Applications/Senrelay.app/Contents/Resources/service/senrelay-service --hook claude-code <event>`, which records the session event in the app's local database so the conversation can be continued later. It exits without doing anything if the app is not installed, not connected, or if the app's own hooks are already present in `~/.claude/settings.json` (it only reads that file to avoid recording twice). Each hook has an 8 second timeout. |
| `skills/contextcore` | Instructions telling Claude when to read and write working memory and how `/contextcore` relay works. |

Environment overrides (optional): `SENRELAY_TOKEN_FILE` for the token path and `SENRELAY_SERVICE` for the service binary.

## Privacy and support

- Privacy policy: <https://senrelay.com/privacy.html>
- Documentation: <https://senrelay.com/claude-code-memory.html>
- Issues: <https://github.com/qingsongcui/ContextCore/issues>

Remove the plugin with `/plugin uninstall senrelay@senrelay`, then choose **Disconnect** in the app to delete the token.

MIT License.
