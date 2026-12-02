#!/usr/bin/env bash
# SC2016: the single quotes below are the point; the container expands the token.
# shellcheck disable=SC2016
# Checks the Telegram bot token from inside the running Hermes container:
# Telegram's getMe answers with the bot's @username when the token works.
#
# The token is never read on the host. Every command below is in single
# quotes, so `$TELEGRAM_BOT_TOKEN` is expanded by the container's shell,
# from the container's own environment, and the call leaves through the
# egress proxy like the agent's own Telegram traffic.
set -euo pipefail

cd "$(dirname "$0")/.."

hermes() { docker compose exec -T hermes "$@"; }

# Is a token configured? The container answers "set" or "unset".
if ! state="$(hermes sh -c 'if [ -n "$TELEGRAM_BOT_TOKEN" ]; then echo set; else echo unset; fi')"; then
  echo "telegram-check: Hermes is not running; start the stack with 'make up'." >&2
  exit 1
fi
if [[ "$state" != set ]]; then
  echo "telegram-check: skipped (TELEGRAM_BOT_TOKEN is empty in .env)"
  exit 0
fi

# Prints only "ok @username" or the reason Telegram gave, never the raw answer.
summarise='
import json, sys
try:
    answer = json.load(sys.stdin)
except ValueError:
    print("FAIL no JSON answer from Telegram (proxy or network problem)")
    sys.exit(1)
if answer.get("ok"):
    print("ok @" + str(answer.get("result", {}).get("username", "?")))
else:
    print("FAIL Telegram said: " + str(answer.get("description", "no reason given"))[:120])
    sys.exit(1)
'

# Inside the container, printf (a shell builtin, so no process argv) writes
# the URL into curl's config on stdin, keeping the token out of curl's argv
# too. The python program is passed as an argument ($1 inside the container).
hermes sh -c 'printf "url = \"https://api.telegram.org/bot%s/getMe\"\n" "$TELEGRAM_BOT_TOKEN" | curl --silent --max-time 15 --config - | python3 -c "$1"' sh "$summarise"
