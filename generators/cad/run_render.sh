#!/usr/bin/env bash
# Render the assembly-guide images (Blender, Cycles + Freestyle).
#
# Usage: run_render.sh <parts.json> <montage.yaml> <outdir> [--preview] [--width W]
#                      [--samples N] [--only titelbild,schritt-07,teile/dach]
#   <parts.json>    export from run_export.sh (GLBs next to it)
#   <montage.yaml>  assembly order, e.g. generators/cad/sense/montage.yaml
#   <outdir>        language asset folder, e.g. docs/_assets/sense/de
#                   (images go to <outdir>/montage/)
#
# Env:
#   BLENDER  Blender binary (default: macOS Blender.app, then PATH)
set -euo pipefail

if [[ $# -lt 3 ]]; then
  echo "usage: $0 <parts.json> <montage.yaml> <outdir> [--preview] [--width W] [--samples N] [--only names]" >&2
  exit 2
fi

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
if [[ ! -x "$blender" ]]; then
  blender="$(command -v blender || true)"
fi
if [[ -z "$blender" ]]; then
  echo "Blender not found; set BLENDER" >&2
  exit 3
fi

exec "$blender" -b --factory-startup --python-exit-code 1 \
  -P "$here/render_steps.py" -- "$@"
