#!/usr/bin/env bash
set -euo pipefail

steam_root="${STEAM_ROOT:-$HOME/.local/share/Steam}"
server_root="$steam_root/steamapps/common/RustDedicated"
identity="solo-local"
server_ip="127.0.0.1"
rcon_password_file="${RCON_PASSWORD_FILE:-$HOME/.config/rust-solo/rcon-password}"

if ! IFS= read -r rcon_password < "$rcon_password_file" || [[ -z "$rcon_password" ]]; then
  printf 'Unable to read RCON password from %s\n' "$rcon_password_file" >&2
  exit 1
fi

if command -v tailscale >/dev/null 2>&1; then
  tailscale_ip="$(tailscale ip -4 2>/dev/null | head -n 1 || true)"
  if [[ "$tailscale_ip" == 100.* ]]; then
    server_ip="$tailscale_ip"
  fi
fi

if [[ ! -x "$server_root/RustDedicated" || ! -x "$server_root/carbon.sh" ]]; then
  printf 'RustDedicated or Carbon is not installed at %s\n' "$server_root" >&2
  exit 1
fi

install -d "$server_root/server/$identity"
cd "$server_root"

exec "$server_root/carbon.sh" \
  -batchmode \
  -nographics \
  -insecure \
  -logfile "$server_root/server/$identity/server.log" \
  +server.ip "$server_ip" \
  +server.port 28015 \
  +server.queryport 28016 \
  +rcon.ip "127.0.0.1" \
  +rcon.port 28017 \
  +rcon.web 1 \
  +rcon.password "$rcon_password" \
  +server.level "Procedural Map" \
  +server.seed 260916 \
  +server.worldsize 2600 \
  +server.maxplayers 2 \
  +server.hostname "Rust Duo Tailscale" \
  +server.description "Private two-player Tailscale server" \
  +server.identity "solo-local" \
  +server.saveinterval 300
