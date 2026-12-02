#!/bin/zsh
cd "$(dirname "$0")"
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"
if [ -f dist/index.html ]; then
  node serve.mjs --open
else
  if [ ! -d node_modules ]; then
    npm install || exit 1
  fi
  npm run dev -- --port 5173 --open
fi
