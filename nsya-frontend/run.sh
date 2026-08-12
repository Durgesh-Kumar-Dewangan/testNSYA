#!/usr/bin/env bash
# Serves the NSYA frontend as static files on http://127.0.0.1:5500
set -e
cd "$(dirname "$0")"
echo "Starting frontend on http://127.0.0.1:5500 ..."
python3 -m http.server 5500 --bind 127.0.0.1
