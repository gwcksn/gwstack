#!/bin/sh
# Installs the Ponytail plugin that gwstack loads. Safe to run again.
set -e
command -v claude >/dev/null || { echo "claude not found: install Claude Code first, then run this again." >&2; exit 1; }
if claude plugin list | grep -q 'ponytail@'; then
  echo "Ponytail is already installed."
else
  claude plugin marketplace add https://github.com/DietrichGebert/ponytail.git
  claude plugin install ponytail@ponytail
fi
