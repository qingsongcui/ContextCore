#!/bin/sh
# Forward a Claude Code lifecycle event to the local Senrelay service.
# Exits 0 silently (never blocks Claude Code) when the app is missing or not connected,
# or when the app already installed its own global hooks, so events are not captured twice.
case "$1" in session-start|prompt|stop) ;; *) exit 0 ;; esac
SERVICE="${SENRELAY_SERVICE:-/Applications/Senrelay.app/Contents/Resources/service/senrelay-service}"
[ -x "$SERVICE" ] || exit 0
[ -r "${SENRELAY_TOKEN_FILE:-$HOME/.contextcore/credentials/claude-code.token}" ] || exit 0
if grep -qE -- "--hook claude-code|cc_hook.py.? claude-code" "$HOME/.claude/settings.json" 2>/dev/null; then
  exit 0
fi
exec "$SERVICE" --hook claude-code "$1"
