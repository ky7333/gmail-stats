#!/bin/bash

# Gmail Stats Setup Script
echo "======================================"
echo "Gmail Stats - Setup Script"
echo "======================================"

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"

# Check if PostgreSQL is installed
if ! command -v psql &> /dev/null; then
    echo "⚠ PostgreSQL not found. Installing..."
    brew install postgresql@14
    brew services start postgresql@14
else
    echo "✓ PostgreSQL found"
fi

# Create virtual environment
echo ""
echo "Creating virtual environment..."
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
echo ""
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Check if .env exists
if [ ! -f .env ]; then
    echo ""
    echo "⚠ .env file not found. Copying from .env.example..."
    cp .env.example .env
    echo "✓ Created .env file. Please edit it with your credentials."
fi

# Check if credentials.json exists
if [ ! -f credentials.json ]; then
    echo ""
    echo "⚠ credentials.json not found."
    echo "  Please download OAuth credentials from Google Cloud Console:"
    echo "  https://console.cloud.google.com/"
fi

# Create database
echo ""
echo "Setting up PostgreSQL database..."
read -p "Enter PostgreSQL username (default: postgres): " DB_USER
DB_USER=${DB_USER:-postgres}

read -p "Create database 'gmail_stats'? (y/n): " CREATE_DB
if [ "$CREATE_DB" = "y" ]; then
    createdb -U $DB_USER gmail_stats 2>/dev/null
    if [ $? -eq 0 ]; then
        echo "✓ Database created"
    else
        echo "⚠ Database may already exist or creation failed"
    fi

    # Initialize database
    read -p "Initialize database with schema? (y/n): " INIT_DB
    if [ "$INIT_DB" = "y" ]; then
        psql -U $DB_USER -d gmail_stats -f init_database.sql
        if [ $? -eq 0 ]; then
            echo "✓ Database schema initialized"
        else
            echo "✗ Failed to initialize database schema"
        fi
    fi
fi

echo ""
echo "======================================"
echo "Setup Complete!"
echo "======================================"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your database credentials"
echo "2. Download credentials.json from Google Cloud Console"
echo "3. Run: source .venv/bin/activate"
echo "4. Run: python main.py scrape"
echo ""
echo "See README.md for detailed instructions."
