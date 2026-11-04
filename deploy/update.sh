#!/usr/bin/env bash
# Pull the latest main, rebuild both apps and (re)start them with pm2: bash ~/Soalnya/deploy/update.sh
set -euo pipefail

# Wrapped in a function so bash has read the whole script before git pull may rewrite it
main() {
  cd "$(dirname "$0")/.."
  git pull --ff-only
  (cd backend && uv sync --locked --no-dev)
  # Same origin as the backend behind nginx; baked in at build time
  (cd frontend && bun install --frozen-lockfile && NEXT_PUBLIC_API_URL=/api/v1 bun run build)
  pm2 startOrReload deploy/ecosystem.config.cjs
  pm2 save
}
main "$@"
