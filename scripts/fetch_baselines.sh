#!/usr/bin/env bash
# Fetch the motion2code baseline (MIT, Lovis Odin) at the commit our reproduction was run against.
set -euo pipefail
cd "$(dirname "$0")/.."
REPO=https://github.com/lovisdotio/motion2code
COMMIT=0f00328
mkdir -p third_party
if [ ! -d third_party/motion2code ]; then
  git clone "$REPO" third_party/motion2code
fi
git -C third_party/motion2code checkout --quiet "$COMMIT"
echo "motion2code at $(git -C third_party/motion2code rev-parse --short HEAD)"
