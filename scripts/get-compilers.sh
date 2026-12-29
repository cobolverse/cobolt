#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Fetch the explorer's other compilers into deps/, at the commits the Pages
# build pins (.github/workflows/pages.yml), and bootstrap ourobol:
#
#   scripts/get-compilers.sh && make site
#
# Needs git, and gcobol-16 to bootstrap ourobol (BOOT=cobc uses GnuCOBOL).
set -euo pipefail
cd "$(dirname "$0")/.."
pin() { sed -n "s/^ *$1: *\([0-9a-f]\{40\}\).*/\1/p" .github/workflows/pages.yml; }
fetch() { # name sha
  local dir=deps/$1
  if [ ! -d "$dir/.git" ]; then
    git clone -q "https://github.com/cobolverse/$1" "$dir"
  fi
  git -C "$dir" fetch -q origin "$2" 2>/dev/null || git -C "$dir" fetch -q origin
  git -C "$dir" checkout -q "$2"
  echo "get-compilers: $1 at $(git -C "$dir" rev-parse --short HEAD)"
}
mkdir -p deps
fetch cobol2rust "$(pin COBOL2RUST_SHA)"
fetch ourobol "$(pin OUROBOL_SHA)"
fetch cobasm "$(pin COBASM_SHA)"
make -C deps/ourobol -s ${BOOT:+BOOT=$BOOT}
echo "get-compilers: done. make site builds the explorer with them."
