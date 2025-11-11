#!/bin/bash

# Setup script for PDF QA API

echo "🚀 Setting up PDF QA API..."

# Check Python version
echo "📌 Checking Python version..."
python3 --version

# Create virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "✨ Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️ Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "✅ .env file created. Please configure it before running the app."
else
    echo "✅ .env file already exists."
fi

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p uploads data/chromadb

echo ""
echo "✅ Setup complete!"
echo ""
echo "📋 Next steps:"
echo "1. Install Ollama: curl -fsSL https://ollama.com/install.sh | sh"
echo "2. Pull a model: ollama pull gemma"
echo "3. Start Ollama: ollama serve"
echo "4. Configure .env file with your settings"
echo "5. Run the app: python -m uvicorn app.main:app --reload"
echo ""
echo "📚 For more information, see README.md"
