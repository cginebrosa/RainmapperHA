#!/bin/zsh
set -eu
cd -- "${0:A:h}"
export PATH="${PATH}:/opt/homebrew/bin:/usr/local/bin"
if [[ ! -f local/runtime/map-assistant/ha-bridge.json ]]; then
  if [[ "${1:-}" == --auto ]]; then exit 0; fi
  .venv/bin/python -B -m assistant.map.bridge --pair
  read -r "?Cuando hayas guardado la clave y reiniciado Rainmapper, pulsa Intro para conectar. "
fi
# Both manual and Qwen launches use the same lock, released on exit.
zmodload zsh/system
lock=local/runtime/map-assistant/bridge.lock
touch "$lock"
zsystem flock -e -t 0 "$lock" || { print -u2 "El enlace del mapa ya está activo."; exit 1; }
exec .venv/bin/python -B -m assistant.map.bridge
