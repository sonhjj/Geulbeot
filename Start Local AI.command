#!/bin/bash
set -eu
cd "$(dirname "$0")"
model="${GEULBEOT_MODEL:-.local-ai/models/blobs/sha256-183715c435899236895da3869489cc30ac241476b4971a20285b1a462818a5b4}"
runner="${GEULBEOT_LLAMA_SERVER:-.local-ai/bin/llama-server}"
if [[ ! -x "$runner" || ! -r "$model" ]]; then
    echo "README.md의 로컬 모델 준비 단계를 확인해 주세요." >&2
    exit 1
fi
"$runner" -m "$model" --host 127.0.0.1 --port 8081 -c 8192 &
model_pid=$!
trap 'kill "$model_pid" 2>/dev/null || true' EXIT
python3 backend/server.py serve
