#!/usr/bin/env bash
# Corre en la Mac de prueba, antes del agente: abre el túnel y deja su dirección CIFRADA en
# refs/vivo/<número>-<persona>. Solo quien tiene la llave privada puede verla.
# Si algo falla, la prueba sigue igual, sin vista en vivo.
set -euo pipefail
: "${UDID:?}" "${PERSONA:?}" "${GH_TOKEN:?}" "${NUMERO:?}"
T=${RUNNER_TEMP:-/tmp}
curl -fsSL --retry 3 -o "$T/cf.tgz" https://github.com/cloudflare/cloudflared/releases/download/2026.12.2/cloudflared-darwin-arm64.tgz
echo "9a01239dc2fbdb1af4b7ea7230db612069ae2e6a2ca4466ee70e18b04b7156e3  $T/cf.tgz" | shasum -a 256 -c - >/dev/null
tar xzf "$T/cf.tgz" -C "$T"
CLAVE=$(openssl rand -hex 24); echo "::add-mask::$CLAVE"
# Los procesos que quedan encendidos no reciben el permiso de GitHub.
env -u GH_TOKEN VIVO_CLAVE="$CLAVE" nohup python3 vivo/transmitir.py >/dev/null 2>&1 &
env -u GH_TOKEN nohup "$T/cloudflared" tunnel --no-autoupdate --url http://127.0.0.1:8717 > "$T/tunel.log" 2>&1 &
URL=""
for _ in $(seq 1 40); do
  URL=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$T/tunel.log" | grep -v '//api\.' | head -1 || true)
  [ -n "$URL" ] && break; sleep 1
done
[ -n "$URL" ] || { echo "Sin túnel: la prueba sigue sin vista en vivo"; exit 1; }
echo "::add-mask::$URL"
rm -rf "$T/vivo" && mkdir "$T/vivo"
printf '{"url":"%s/%s/pantalla.jpg","persona":"%s","equipo":"%s"}' "$URL" "$CLAVE" "$PERSONA" "${DEVICE:-}" |
  openssl pkeyutl -encrypt -pubin -inkey results_public.pem -pkeyopt rsa_padding_mode:oaep -out "$T/vivo/vivo.enc"
cd "$T/vivo" && git init -q && git add vivo.enc
git -c user.name=ci -c user.email=ci@localhost commit -qm "vista en vivo (cifrada)"
AUTH=$(printf 'x-access-token:%s' "$GH_TOKEN" | base64 | tr -d '\n'); echo "::add-mask::$AUTH"
GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com/.extraheader GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $AUTH" \
  git push -q --force "https://github.com/$GITHUB_REPOSITORY.git" "HEAD:refs/vivo/$NUMERO-$PERSONA"
echo "Vista en vivo encendida"
