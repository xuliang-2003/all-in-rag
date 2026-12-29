#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
mkdir -p .cache
nohup .venv/bin/python -u server.py > .cache/server.log 2>&1 < /dev/null &
