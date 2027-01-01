#!/bin/bash
set -euo pipefail

CDPATH='' cd -- "$(dirname "$0")"
exec ./cherry_start.sh --open-app --llama-chat "$@"
