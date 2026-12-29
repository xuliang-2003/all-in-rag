#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
mkdir -p .cache
nohup .venv/bin/python -u server.py > .cache/server.log 2>&1 < /dev/null &
pid=$!
for attempt in {1..90}; do
  if grep -q 'Recipes ' .cache/server.log; then
    tail -n 1 .cache/server.log
    exit 0
  fi
  if ! kill -0 "$pid" 2>/dev/null; then
    echo "Service exited. See code/C8/webapp/.cache/server.log"
    exit 1
  fi
  sleep 1
done
echo "Index build still in progress."
