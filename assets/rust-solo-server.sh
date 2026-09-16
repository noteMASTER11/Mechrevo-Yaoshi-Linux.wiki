#!/usr/bin/env bash
set -euo pipefail

steam_root="${STEAM_ROOT:-$HOME/.local/share/Steam}"
server_root="$steam_root/steamapps/common/RustDedicated"
identity="solo-local"

if [[ ! -x "$server_root/RustDedicated" ]]; then
  printf 'RustDedicated is not installed at %s\n' "$server_root" >&2
  exit 1
fi

install -d "$server_root/server/$identity"
cd "$server_root"

exec "$server_root/RustDedicated" \
  -batchmode \
  -nographics \
  -insecure \
  -logfile "$server_root/server/$identity/server.log" \
  +server.ip 127.0.0.1 \
  +server.port 28015 \
  +server.queryport 28016 \
  +server.level "Procedural Map" \
  +server.seed 260916 \
  +server.worldsize 2000 \
  +server.maxplayers 1 \
  +server.hostname "Rust Solo Local" \
  +server.description "Private single-player localhost server" \
  +server.identity "solo-local" \
  +server.saveinterval 300
