#!/usr/bin/env bash

set -e

echo "=================================================="
echo "🚀 Setting up AutoFlow Monorepo Environment..."
echo "=================================================="

# 1. Environment file setup
if [ ! -f .env ]; then
    echo "📋 Creating .env file from .env.example..."
    cp .env.example .env
else
    echo "✅ .env file already exists."
fi

# 2. Frontend setup
echo "📦 Installing Frontend Dependencies..."
cd frontend
npm install
cd ..

# 3. Backend setup
echo "🐍 Setting up Backend Virtual Environment..."
cd backend
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi
source venv/bin/activate
pip install --upgrade pip
pip install -e .
cd ..

# 4. Ollama Availability Diagnostics
echo "🤖 Checking Ollama Service Status..."
if command -v ollama >/dev/null 2>&1; then
    echo "  ✓ Ollama CLI found."
    if curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
        echo "  ✓ Ollama daemon is running at http://localhost:11434"
    else
        echo "  ⚠️ Ollama is installed but daemon is not currently running. Start with 'ollama serve'."
    fi
else
    echo "  ⚠️ Ollama CLI not found. Install from https://ollama.com to enable prompt parsing."
fi

echo "=================================================="
echo "✨ AutoFlow setup completed successfully!"
echo "To start services:"
echo "  Docker Compose: npm run docker:up"
echo "  Backend Local:  cd backend && source venv/bin/activate && uvicorn app.main:app --reload"
echo "  Frontend Local: cd frontend && npm run dev"
echo "  Run Tests:      cd backend && source venv/bin/activate && pytest ../tests/backend"
echo "=================================================="
