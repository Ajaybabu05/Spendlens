#!/bin/bash

echo "🚀 Starting SpendLens..."
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt --quiet

# Initialize database
echo "🗄️  Initializing database..."
python -c "from app import init_db; init_db()"

echo ""
echo "✅ Setup complete!"
echo ""
echo "🌐 Starting SpendLens on http://localhost:5000"
echo "   Press Ctrl+C to stop the server"
echo ""

# Run the application
python app.py