#!/usr/bin/env bash
set -euo pipefail

CDPATH='' cd -- "$(dirname "$0")"

# Finder and the no-argument shortcut use the local Rainmapper data copy.
if [ "$#" -eq 0 ]; then
    set -- --vision --ui-mcp-proxy --local
fi

exec .venv/bin/python -B -m assistant.map.llama_chat "$@"
