#!/bin/bash
set -e

# If workspace is empty (or no package.json), initialize from template
if [ ! -f "/workspace/package.json" ]; then
    echo "Initializing new Next.js project from template..."
    cp -r /opt/template/. /workspace/
    echo "Project files copied."
fi

# Ensure dependencies are installed (in case user messed up or it's a new run)
if [ ! -d "/workspace/node_modules" ]; then
    echo "Installing dependencies..."
    npm install
fi

# Start dev server if not running
# We check for port 3000 usage
if ! lsof -i :3000 > /dev/null; then
    echo "Starting Next.js dev server..."
    nohup npm run dev -- -p 3000 -H 0.0.0.0 > server.log 2>&1 &
fi

exec "$@"