#!/bin/sh
# Copy the warehouse skill from the hoteltime-schema repo into this repo. Run after tools/gen_warehouse.py there, then commit + push here.
set -eu
cd "$(dirname "$0")/.."
SRC="${1:-../hoteltime-schema}/warehouse/hoteltime/"
DEST=skills/query-warehouse
mkdir -p "$DEST"
rsync -a --delete --exclude .DS_Store --exclude __pycache__ "$SRC" "$DEST/"
echo "copied $SRC to $DEST"
