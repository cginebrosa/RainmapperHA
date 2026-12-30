#!/usr/bin/env bash
set -euo pipefail

CDPATH='' cd -- "$(dirname "$0")"

# Without arguments, use the Mac's setup for Rainmapper and Home Assistant.
if [ "$#" -eq 0 ]; then
    set -- --vision --ui-mcp-proxy
fi

exec .venv/bin/python -B -m assistant.map.llama_chat "$@"
