#!/usr/bin/env bash
# Install the pinned Gitleaks for Linux x64 into the directory given as $1. The download must match
# the checksum from the project's published checksums file. Bump version and checksum together.
set -euo pipefail

VERSION=8.30.1
SHA256=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb

target="${1:?usage: install_gitleaks.sh <directory>}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

curl -fsSL --retry 3 -o "$tmp/gitleaks.tgz" \
  "https://github.com/gitleaks/gitleaks/releases/download/v${VERSION}/gitleaks_${VERSION}_linux_x64.tar.gz"
echo "${SHA256}  $tmp/gitleaks.tgz" | sha256sum --check --strict -
mkdir -p "$target"
tar xzf "$tmp/gitleaks.tgz" -C "$target" gitleaks
