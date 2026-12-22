#!/bin/bash
# once per fresh machine; run from anywhere
set -e
K=$(cd "$(dirname "$0")" && pwd); mkdir -p $K/models; cd $K/models
pip install --break-system-packages -q sherpa-onnx soundfile numpy scipy librosa piper-tts playwright pillow
B=https://github.com/k2-fsa/sherpa-onnx/releases/download
[ -d vits-piper-fa_IR-ganji-medium ] || curl -sfL $B/tts-models/vits-piper-fa_IR-ganji-medium.tar.bz2 | tar xj
[ -d sherpa-onnx-whisper-small ] || curl -sfL $B/asr-models/sherpa-onnx-whisper-small.tar.bz2 | tar xj
python3 -c "from playwright.sync_api import sync_playwright as s
with s() as p: p.chromium.launch().close()" || playwright install chromium
