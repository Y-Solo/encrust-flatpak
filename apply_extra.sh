#!/bin/sh
# Runs once at install/update time inside the Flatpak sandbox (offline, only
# the runtime /usr and /app/extra are bound). Unpacks the official Encrust .deb
# and .mcpb (GUI, CLI, MCP server + engine) into /app/extra and removes both
# archives.
set -eu

extra_root="${EXTRA_ROOT:-/app/extra}"
cd "$extra_root"
[ -f encrust.deb ] || { echo "missing extra-data: encrust.deb" >&2; exit 1; }
[ -f encrust.mcpb ] || { echo "missing extra-data: encrust.mcpb" >&2; exit 1; }

rm -rf encrust encrust-mcp work
mkdir -p encrust encrust-mcp work

bsdtar -xf encrust.deb -C work
found=0
for f in work/data.tar.*; do
    [ -f "$f" ] || continue
    bsdtar --no-same-owner -xf "$f" -C encrust
    found=1
done
[ "$found" = 1 ] || { echo "data.tar.* missing from encrust.deb" >&2; exit 1; }

# The .mcpb is a zip containing manifest.json, icon.png and server/{encrust,encrust-mcp}.
bsdtar --no-same-owner -xf encrust.mcpb -C encrust-mcp

[ -x encrust/usr/bin/encrust-gui ] || { echo "encrust-gui missing after unpack" >&2; exit 1; }
[ -x encrust/usr/bin/encrust ] || { echo "encrust CLI missing after unpack" >&2; exit 1; }
[ -x encrust-mcp/server/encrust-mcp ] || { echo "encrust-mcp missing after unpack" >&2; exit 1; }
[ -x encrust-mcp/server/encrust ] || { echo "encrust engine missing from .mcpb" >&2; exit 1; }

rm -rf work encrust.deb encrust.mcpb
