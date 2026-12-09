#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive

echo "[brev-setup] Installing system dependencies and Ollama..."
sudo apt-get update -y
sudo apt-get install -y git curl jq python3-venv python3-pip

if ! command -v ollama >/dev/null 2>&1; then
  curl -fsSL https://ollama.com/install.sh | sh
fi

# Start Ollama service if systemd is available, otherwise run in background
if command -v systemctl >/dev/null 2>&1 && systemctl is-system-running --quiet 2>/dev/null; then
  sudo systemctl enable --now ollama || true
fi
if ! curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  nohup ollama serve >/tmp/ollama.log 2>&1 &
  sleep 4
fi

echo "[brev-setup] Pulling candidate open-weight evaluation models..."
ollama pull qwen2.5-coder:14b || true
ollama pull llama3.1:8b || true

mkdir -p /workspace /workspace/eval-archives
cd /workspace

echo "[brev-setup] Cloning agent-escape-lab and varselio-commercial..."
if [ ! -d /workspace/agent-escape-lab ]; then
  git clone "${AGENT_ESCAPE_LAB_REPO:-https://github.com/lemonbanan4/agent-escape-lab.git}" /workspace/agent-escape-lab
fi
cd /workspace/agent-escape-lab
git checkout "${AGENT_ESCAPE_LAB_REF:-master}" || true

if [ ! -d /workspace/varselio-commercial ]; then
  if [ -n "${VARSELIO_COMMERCIAL_REPO:-}" ]; then
    git clone "$VARSELIO_COMMERCIAL_REPO" /workspace/varselio-commercial
    cd /workspace/varselio-commercial
    git checkout "${VARSELIO_COMMERCIAL_REF:-15cb1c8}" || true
  else
    echo "[brev-setup] NOTE: Set VARSELIO_COMMERCIAL_REPO (private repo URL/token) to clone varselio-commercial."
  fi
fi

cd /workspace/agent-escape-lab
python3 -m venv .venv-eval
.venv-eval/bin/pip install --upgrade pip
if [ -f pyproject.toml ] || [ -f requirements.txt ]; then
  .venv-eval/bin/pip install -e . 2>/dev/null || .venv-eval/bin/pip install -r requirements.txt 2>/dev/null || true
fi
if [ -d /workspace/varselio-commercial ]; then
  .venv-eval/bin/pip install -e /workspace/varselio-commercial --no-build-isolation 2>/dev/null || true
fi

echo "[brev-setup] Done. Ready for C3/C4 ablations in /workspace/agent-escape-lab."