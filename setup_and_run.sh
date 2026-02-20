#!/bin/bash

# Exit on error
set -e

echo "=== Agent Platform Setup & Run ==="

# 1. Install Backend Dependencies
echo "[*] Installing backend dependencies..."
pip install -r requirements.txt

# 2. Check Environment Variables
if [ ! -f .env ]; then
    echo "[!] .env file not found."
    if [ -f .env.example ]; then
        echo "[*] Creating .env from .env.example..."
        cp .env.example .env
        echo "⚠️  PLEASE EDIT .env AND ADD YOUR GEMINI_API_KEY BEFORE CONTINUING."
        echo "   (Press Enter to continue after editing, or Ctrl+C to exit)"
        read -r
    else
        echo "[!] .env.example not found. Please create .env manually."
        exit 1
    fi
fi

# 3. Apply Migrations
echo "[*] Applying migrations..."
python manage.py migrate

# 4. Pre-pull Docker Image
echo "[*] Pulling Docker image (node:20-slim)..."
docker pull node:20-slim

# 5. Frontend Setup
if [ -d "frontend" ]; then
    echo "[*] Setting up Frontend..."
    cd frontend
    if [ ! -d "node_modules" ]; then
        echo "    -> Installing npm packages..."
        npm install
    fi
    cd ..
fi

echo ""
echo "=== SETUP COMPLETE ==="
echo ""
echo "To run the platform, you need TWO terminals:"
echo ""
echo "Terminal 1 (Backend):"
echo "  python manage.py runserver 0.0.0.0:8000"
echo ""
echo "Terminal 2 (Frontend):"
echo "  cd frontend"
echo "  npm run dev"
echo ""
echo "Then open http://localhost:5173 to use the App."
echo ""
