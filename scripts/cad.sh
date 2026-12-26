#!/usr/bin/env bash
set -euo pipefail
# Run with a fresh destination outside the checkout.
dest=${1:?Provide a new installation directory}
mkdir "$dest"
cd "$dest"
curl -fL --retry 2 -o suite.tgz https://github.com/YosysHQ/oss-cad-suite-build/releases/download/2026-06-01/oss-cad-suite-linux-x64-20260601.tgz
echo 'c5f6097b0b2741756b861c87ff6f1ed28fcc1598a5c19c7b72e83811b668c45e  suite.tgz' | sha256sum -c -
tar -xzf suite.tgz
./oss-cad-suite/bin/yosys -V
