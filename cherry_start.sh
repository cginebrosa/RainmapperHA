#!/bin/bash
set -euo pipefail

CDPATH='' cd -- "$(dirname "$0")"
# Finder may start Terminal without Homebrew on PATH.
export PATH="${PATH}:/opt/homebrew/bin:/usr/local/bin"
exec .venv/bin/python -B -m assistant.map.cherry "$@"
