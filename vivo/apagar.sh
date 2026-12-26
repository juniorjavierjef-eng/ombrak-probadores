#!/usr/bin/env bash
# Al terminar: cierra el túnel y borra la dirección publicada.
set -uo pipefail
pkill -f vivo/transmitir.py; pkill -f cloudflared
AUTH=$(printf 'x-access-token:%s' "$GH_TOKEN" | base64 | tr -d '\n'); echo "::add-mask::$AUTH"
GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com/.extraheader GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $AUTH" \
  git push -q "https://github.com/$GITHUB_REPOSITORY.git" ":refs/vivo/$NUMERO-$PERSONA" 2>/dev/null || true
