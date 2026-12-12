#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
archive=twebproxy-manager-v0.9.0-rc4-distribution.tar.gz
manifest="$archive.sha256"
[[ -f "$archive" && ! -L "$archive" && -f "$manifest" && ! -L "$manifest" ]] || {
  printf 'Keep install.sh, %s and %s together.\n' "$archive" "$manifest" >&2
  exit 1
}
mapfile -t lines < "$manifest"
pattern="^([0-9a-f]{64})  ${archive//./\\.}$"
if [[ ${#lines[@]} != 1 || ! ${lines[0]} =~ $pattern ]]; then
  printf 'Invalid checksum file for %s.\n' "$archive" >&2
  exit 1
fi
digest=${BASH_REMATCH[1]}
if [[ $# != 1 || $1 != "$digest" ]]; then
  printf 'Usage: sudo bash install.sh APPROVED_RUNTIME_SHA256\nUse the digest obtained independently from the approved release.\n' >&2
  exit 1
fi
sha256sum --strict -c -- "$manifest"
if [[ $EUID != 0 || ! -x /usr/local/sbin/twebproxy ]]; then
  printf 'Run as root on an existing RC3 or compatible RC2 installation.\n' >&2
  exit 1
fi
exec /usr/local/sbin/twebproxy manager-update --archive "$PWD/$archive" --sha256 "$digest"
