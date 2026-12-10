#!/usr/bin/env bash
# Run as root. Official installation procedure: https://gvisor.dev/docs/user_guide/install/
set -euo pipefail
stage=$(mktemp -d /tmp/lab24-gvisor.XXXXXX)
cd "$stage"
base=https://storage.googleapis.com/gvisor/releases/release/latest/$(uname -m)
curl -fL --retry 2 "$base/gvisor.tar.bz2" -o gvisor.tar.bz2
curl -fL --retry 2 "$base/gvisor.tar.bz2.sha512" -o gvisor.tar.bz2.sha512
sha512sum -c gvisor.tar.bz2.sha512
tar -xjf gvisor.tar.bz2 -C /usr/local/bin
runsc install
systemctl reload docker
runsc --version
docker run --rm --runtime=runsc alpine uname -r
docker run --rm --runtime=runsc --cap-add=SYSLOG alpine dmesg
