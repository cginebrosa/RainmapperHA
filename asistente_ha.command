#!/bin/zsh
set -eu
cd -- "${0:A:h}"
export PATH="${PATH}:/opt/homebrew/bin:/usr/local/bin"
if [[ ! -f local/runtime/map-assistant/ha-bridge.json ]]; then
  .venv/bin/python -B -m assistant.map.bridge --pair
  read -r "?Cuando hayas guardado la clave y reiniciado Rainmapper, pulsa Intro para conectar. "
fi
exec .venv/bin/python -B -m assistant.map.bridge
