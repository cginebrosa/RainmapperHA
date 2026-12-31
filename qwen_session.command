#!/bin/bash
set -euo pipefail
CDPATH='' cd -- "$(dirname "$0")"
exec mcp/.venv/bin/python -B -m assistant.evaluation.mcp_session
