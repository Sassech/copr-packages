#!/usr/bin/env bash
# SRPM hook for stremio-linux-shell(-git): downloads the prebuilt Stremio
# streaming server that build.rs would fetch at build time (COPR builds run
# offline). The version comes from [package.metadata.server] in Cargo.toml and
# the base URL from SERVER_URL in build.rs, so nothing is hardcoded here.
#
# Usage: stremio-server.sh <source-tree> <sources-dir>
# Prints the %global lines the spec needs (server_version).
set -euo pipefail

die() { printf 'stremio-server hook: error: %s\n' "$*" >&2; exit 1; }

(($# == 2)) || die "usage: stremio-server.sh <source-tree> <sources-dir>"
tree="$1" sources="$2"

version="$(awk '/^\[/ { in_server = ($0 == "[package.metadata.server]") }
    in_server && $1 == "version" { gsub(/[" ]/, "", $3); print $3; exit }' "$tree/Cargo.toml")"
[[ -n $version ]] || die "no version in [package.metadata.server] of Cargo.toml"

base_url="$(sed -n 's/^const SERVER_URL: &str = "\(.*\)";$/\1/p' "$tree/build.rs")"
[[ -n $base_url ]] || die "no SERVER_URL constant in build.rs"

curl -fsSL --retry 3 -o "$sources/stremio-server-${version}.js" \
    "${base_url}/${version}/desktop/server.js"
printf '%%global server_version %s\n' "$version"
