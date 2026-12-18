#!/bin/sh
# Install uv 0.13.17 and Python 3.14.11 inside this repository.
# Does not replace ~/.local/bin/uv and does not touch Compliance Copilot.

set -eu

ROOT=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
VERSION=0.13.17
ASSET="uv-aarch64-apple-darwin.tar.gz"
SHA256="12d7e5283a4107716389940d8b7b9eff3e5e8152edf3cf51b26d3a7b6736b4ab"
URL="https://github.com/astral-sh/uv/releases/download/${VERSION}/${ASSET}"
DEST="$ROOT/.tools/uv"

if [ "$(uname -s)" != "Darwin" ] || [ "$(uname -m)" != "arm64" ]; then
  echo "bootstrap.sh downloads the macOS arm64 build of uv ${VERSION}. This machine is $(uname -s) $(uname -m)." >&2
  exit 1
fi

mkdir -p "$DEST"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

curl --proto '=https' --tlsv1.2 -fsSL "$URL" -o "$TMP/$ASSET"
echo "$SHA256  $TMP/$ASSET" | shasum -a 256 -c -
tar -xzf "$TMP/$ASSET" -C "$TMP"
install -m 755 "$TMP/uv-aarch64-apple-darwin/uv" "$DEST/uv"
install -m 755 "$TMP/uv-aarch64-apple-darwin/uvx" "$DEST/uvx"

if [ -x "$HOME/.local/bin/uv" ]; then
  echo "Global uv left unchanged: $("$HOME/.local/bin/uv" --version)"
fi

"$ROOT/scripts/uv" --version
"$ROOT/scripts/uv" python install 3.14.11
"$ROOT/scripts/uv" sync --all-groups
"$ROOT/scripts/uv" run pytest
"$ROOT/scripts/uv" run ruff check src tests
"$ROOT/scripts/uv" run mypy
