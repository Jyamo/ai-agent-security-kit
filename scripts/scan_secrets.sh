#!/usr/bin/env bash
# Scan the files in the current directory for secrets and, when BASE is set, every commit in
# BASE..HEAD. The commit scan catches a secret that was added and then deleted.
#
# Gitleaks reports "no leaks" and exits 0 in several cases where it did not really look. Each guard
# below closes one of them, and tests/unit/test_secret_scan.py covers each guard.
set -euo pipefail

config="$(cd "$(dirname "$0")" && pwd)/gitleaks.toml"
log="$(mktemp)"
trap 'rm -f "$log"' EXIT

# Gitleaks always honours this file, and has no option to turn that off.
if [ -e .gitleaksignore ]; then
  echo "refusing to scan: .gitleaksignore can hide findings"
  exit 1
fi

scan() {
  # An inline "gitleaks:allow" comment must not hide a finding. --verbose prints where each finding
  # is, and --redact keeps the secret itself out of the CI log.
  gitleaks "$@" --config "$config" --ignore-gitleaks-allow --verbose --redact --no-banner --no-color 2>&1 |
    tee "$log"
  # Gitleaks exits 0 when the git command it runs fails, and only logs the error.
  if grep -qE '\b(ERR|FTL)\b' "$log"; then
    echo "refusing to pass: the scanner logged an error"
    exit 1
  fi
}

scan dir .

if [ -n "${BASE:-}" ]; then
  range="$BASE..${HEAD:?HEAD must be set when BASE is set}"
  count="$(git rev-list --count "$range")" # fails if either commit is unknown
  if [ "$count" -eq 0 ]; then
    echo "refusing to pass: no commits in $range"
    exit 1
  fi
  # -m: also show what a merge commit changed. --text: a .gitattributes file can't hide a diff.
  scan git . --log-opts "-m --text $range"
fi
