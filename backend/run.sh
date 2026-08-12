#!/usr/bin/env bash
# Starts the NSYA FastAPI backend on http://127.0.0.1:8000
set -e
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install -q --upgrade pip

# Install a CPU-only PyTorch build FIRST, before the rest of requirements.
# sentence-transformers (used for RAG retrieval, see requirements.txt) pulls
# in PyTorch as a dependency — left to its default, pip grabs a CUDA-enabled
# build that tries to download/load NVIDIA GPU libraries even on machines
# with no GPU, adding multiple unnecessary gigabytes and, on some setups,
# failing to import entirely. Installing the CPU-only wheel first means the
# later `pip install -r requirements.txt` sees torch already satisfied and
# doesn't re-pull the CUDA variant. If this specific line fails (e.g. no
# internet route to download.pytorch.org), it's safe to ignore — the app
# still runs fine without RAG retrieval, just falling back to naive context
# for lesson generation.
pip install -q torch --index-url https://download.pytorch.org/whl/cpu || echo "  (CPU-only torch install skipped/failed — RAG retrieval will be unavailable, everything else still works)"

pip install -q -r requirements.txt

mkdir -p uploads
echo "Starting backend on http://127.0.0.1:8000 (docs at /docs) ..."
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
