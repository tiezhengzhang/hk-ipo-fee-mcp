#!/usr/bin/env bash
# Usage: ./set_github_user.sh <github-username>   -- fills REPLACE_GITHUB_USER in README/pyproject/server.json
set -euo pipefail; u="${1:?github username}"; [[ "$u" =~ ^[A-Za-z0-9-]+$ ]] || { echo "bad username"; exit 1; }
sed -i "s/REPLACE_GITHUB_USER/$u/g" README.md pyproject.toml server.json glama.json
grep -n "$u" README.md pyproject.toml server.json glama.json
