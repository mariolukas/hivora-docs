#!/usr/bin/env bash
# Export every visible part of a FreeCAD assembly to GLB + parts.json.
#
# Usage: run_export.sh [--replace OLD.FCStd=NEW.FCStd ...] <assembly.FCStd> <outdir>
#   <assembly.FCStd>  path relative to $HIVORA_CAD_ROOT (or absolute, inside it)
#   <outdir>          output directory (parts.json + parts/<id>.glb)
#   --replace         relink the assembly's links to bodies in OLD to the body with
#                     the same object name in NEW (both relative to $HIVORA_CAD_ROOT),
#                     e.g. a variant part file; repeatable. Done on the temp copy only.
#
# Env:
#   HIVORA_CAD_ROOT  CAD root (default: ../hivora-sense/3D_Files next to this repo)
#   FREECADCMD       freecadcmd binary (default: macOS FreeCAD.app, then PATH)
#
# The CAD sources are never opened in place: the CAD root is copied to a
# temporary directory first, so FreeCAD cannot touch the originals.
set -euo pipefail

replace=""
while [[ $# -gt 0 && "$1" == --replace ]]; do
  if [[ $# -lt 2 || "$2" != *=* ]]; then
    echo "--replace needs OLD.FCStd=NEW.FCStd" >&2
    exit 2
  fi
  replace="${replace:+$replace;}$2"
  shift 2
done
if [[ $# -ne 2 ]]; then
  echo "usage: $0 [--replace OLD.FCStd=NEW.FCStd ...] <assembly.FCStd> <outdir>" >&2
  exit 2
fi

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "$here/../.." && pwd)"
cad_root="${HIVORA_CAD_ROOT:-$repo_root/../hivora-sense/3D_Files}"
if [[ ! -d "$cad_root" ]]; then
  echo "CAD root not found: $cad_root (set HIVORA_CAD_ROOT)" >&2
  exit 2
fi
cad_root="$(cd "$cad_root" && pwd)"

freecadcmd="${FREECADCMD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
if [[ ! -x "$freecadcmd" ]]; then
  freecadcmd="$(command -v freecadcmd || true)"
fi
if [[ -z "$freecadcmd" ]]; then
  echo "freecadcmd not found; set FREECADCMD" >&2
  exit 3
fi

assembly="$1"
if [[ "$assembly" = /* ]]; then
  case "$assembly" in
    "$cad_root"/*) assembly="${assembly#"$cad_root"/}" ;;
    *) echo "assembly must live inside HIVORA_CAD_ROOT ($cad_root)" >&2; exit 2 ;;
  esac
fi
if [[ ! -f "$cad_root/$assembly" ]]; then
  echo "assembly not found: $cad_root/$assembly" >&2
  exit 2
fi

mkdir -p "$2"
outdir="$(cd "$2" && pwd)"
if [[ "$outdir" = "/" || "$outdir" = "$HOME" ]]; then
  echo "refusing to use $outdir as output directory" >&2
  exit 2
fi
# Remove our own previous output so renamed/removed parts leave no stale GLBs.
# Only parts.json, parts/*.glb and the status marker are touched.
rm -f "$outdir/parts.json" "$outdir/.export_ok"
if [[ -d "$outdir/parts" ]]; then
  find "$outdir/parts" -maxdepth 1 -type f -name '*.glb' -delete
fi

work="$(mktemp -d "${TMPDIR:-/tmp}/hivora-cad.XXXXXX")"
trap 'rm -rf "$work"' EXIT
rsync -a --exclude '*.FCBak' "$cad_root/" "$work/cad/"

EXPORT_CAD_ROOT="$work/cad" \
EXPORT_ASSEMBLY="$assembly" \
EXPORT_OUTDIR="$outdir" \
EXPORT_REPLACE="$replace" \
  "$freecadcmd" "$here/export_assembly.py" > "$work/freecad.log" 2>&1 || true

# freecadcmd does not reliably propagate script errors; the script writes a
# status file as its very last step.
if [[ ! -f "$outdir/.export_ok" ]]; then
  cat "$work/freecad.log" >&2
  echo "export failed" >&2
  exit 1
fi
rm -f "$outdir/.export_ok"
grep -E '^\[export\]' "$work/freecad.log" || true
