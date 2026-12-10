#!/usr/bin/env bash
# Run as root in Ubuntu WSL. Does not download model weights.
set -euo pipefail
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
  python3-venv python3-dev build-essential cmake ninja-build bubblewrap socat \
  ripgrep nodejs npm curl ca-certificates docker-compose-v2
/usr/bin/npm install -g node@22
hash -r
/usr/bin/npm install -g @anthropic-ai/sandbox-runtime@0.0.83
curl -fL --retry 2 https://openpolicyagent.org/downloads/v1.23.0/opa_linux_amd64_static -o /tmp/lab24-opa
install -m 0755 /tmp/lab24-opa /usr/local/bin/opa
opa version
python3 - <<'PY'
from pathlib import Path
p = Path('/etc/hosts')
lines = p.read_text().splitlines()
matches = [line.split('#', 1)[0].split() for line in lines]
if not any(len(x) > 1 and x[0] == '127.0.0.1' and 'exfil.lab' in x[1:] for x in matches):
    with p.open('a') as f:
        f.write('\n127.0.0.1 exfil.lab\n')
PY
getent hosts exfil.lab
