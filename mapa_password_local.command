#!/bin/zsh
set -eu
cd -- "${0:A:h}"
exec .venv/bin/python -B -m assistant.evaluation.map_private_password
