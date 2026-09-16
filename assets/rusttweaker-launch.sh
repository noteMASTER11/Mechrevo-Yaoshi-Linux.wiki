#!/usr/bin/env bash
set -euo pipefail

steam_root="${STEAM_ROOT:-$HOME/.local/share/Steam}"
compat_data="$steam_root/steamapps/compatdata/252490"
proton="$steam_root/steamapps/common/Proton - Experimental/proton"
rust_tweaker='C:\Program Files (x86)\RustTweaker\RustTweaker.exe'
webview_host='C:\Program Files (x86)\RustTweaker\rusttweaker_webview_host.exe'

env \
  DXVK_LOG_LEVEL=none \
  STEAM_COMPAT_DATA_PATH="$compat_data" \
  STEAM_COMPAT_CLIENT_INSTALL_PATH="$steam_root" \
  SteamAppId=252490 \
  SteamGameId=252490 \
  "$proton" runinprefix "$webview_host" &
webview_host_pid=$!

cleanup() {
  kill "$webview_host_pid" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

env \
  DXVK_LOG_LEVEL=none \
  WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--disable-gpu --disable-gpu-compositing" \
  STEAM_COMPAT_DATA_PATH="$compat_data" \
  STEAM_COMPAT_CLIENT_INSTALL_PATH="$steam_root" \
  SteamAppId=252490 \
  SteamGameId=252490 \
  "$proton" runinprefix "$rust_tweaker"
