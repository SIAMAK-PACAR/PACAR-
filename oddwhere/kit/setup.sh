#!/bin/bash
# once per machine: free tools only
pip install --break-system-packages -q bpy kokoro-onnx soundfile scipy opencv-python-headless pillow fonttools brotli
mkdir -p ~/kokoro && cd ~/kokoro
for f in kokoro-v1.0.onnx voices-v1.0.bin; do [ -s $f ] || curl -sL --fail -o $f https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f; done
echo "export KOKORO=$HOME/kokoro"
