#!/bin/sh
# Print the Authorization header for the local Senrelay MCP endpoint.
# The Senrelay app writes this per-install token (mode 0600) when you connect Claude Code.
# The token is never stored in plugin or Claude Code settings.
TOKEN_FILE="${SENRELAY_TOKEN_FILE:-$HOME/.contextcore/credentials/claude-code.token}"
if [ ! -r "$TOKEN_FILE" ]; then
  echo "Senrelay is not connected. Install the Senrelay app and click Connect for Claude Code." >&2
  exit 1
fi
token=$(tr -d ' \r\n' < "$TOKEN_FILE")
case "$token" in
  ""|*[!A-Za-z0-9._~-]*) echo "Senrelay token file is empty or malformed: $TOKEN_FILE" >&2; exit 1 ;;
esac
printf '{"Authorization":"Bearer %s"}\n' "$token"
