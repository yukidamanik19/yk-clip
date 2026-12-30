#!/bin/zsh
set -eu
cd "${0:A:h}"
export PATH="$PWD/venv/bin:/opt/homebrew/opt/ffmpeg-full/bin:/opt/homebrew/bin:$PATH"
export XDG_CACHE_HOME="$PWD/.cache"
export LOCAL_WHISPER_MODEL=base CLIP_LOCAL_MAC=1
export ALLOWED_ORIGINS=http://127.0.0.1:27888
url="$ALLOWED_ORIGINS"
if curl -fsS --max-time 2 "$url/api/health" >/dev/null 2>&1; then
  open "$url"
  exit 0
fi
if [[ -z "${OPENAI_API_KEY:-}" ]]; then
  echo 'OPENAI_API_KEY belum tersedia di Terminal. Jalankan dari shell yang memuat key.'
  exit 1
fi
echo "YK Clip • $url • Tekan Ctrl+C untuk berhenti."
(
  unset OPENAI_API_KEY
  for i in {1..90}; do
    if curl -fsS --max-time 2 "$url/api/health" >/dev/null 2>&1; then
      open "$url"
      exit 0
    fi
    sleep 1
  done
) &
exec ./venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 27888 --no-access-log
