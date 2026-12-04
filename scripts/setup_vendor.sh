#!/usr/bin/env bash
# Fetch the browser libraries that generated pages load from CDNs, so rendering works offline
# and is reproducible. v2ui serves these files in place of the CDN URLs (see src/v2ui/browser.py).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p vendor && cd vendor
for pkg in gsap@3.12.5 flubber@0.4.2; do
  dir="${pkg/@/-}"
  [ -d "$dir" ] && continue
  tgz="$(npm pack --silent "$pkg")"
  mkdir -p "$dir" && tar xzf "$tgz" -C "$dir" --strip-components=1 && rm "$tgz"
  echo "vendored $pkg"
done
