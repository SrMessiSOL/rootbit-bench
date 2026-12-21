#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
if [ ! -x /tmp/rootbit-env/bin/python ]; then
  python -m venv /tmp/rootbit-env
fi
py=/tmp/rootbit-env/bin/python
"$py" -m pip install --disable-pip-version-check solders==0.29.0
nohup "$py" server.py --no-browser </dev/null >/tmp/rootbit-runner.log 2>&1 &
pid=$!
for i in {1..30}; do
  kill -0 "$pid" || { cat /tmp/rootbit-runner.log; exit 1; }
  if curl -fsS http://127.0.0.1:8765/ >/dev/null 2>&1; then
    echo "Rootbit Cloud is ready. Open port 8765 in Ports. Keep it private."
    exit 0
  fi
  sleep 1
done
exit 1
