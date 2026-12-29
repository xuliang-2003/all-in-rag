#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
unset OPENAI_API_KEY AIHUBMIX_API_KEY DASHSCOPE_API_KEY
python -m venv .venv
.venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt || echo 'BM25 fallback enabled'
.venv/bin/python vectors.py || echo 'Model download unavailable. BM25 fallback enabled'
.venv/bin/python photos.py || echo 'Illustrated placeholders enabled'
