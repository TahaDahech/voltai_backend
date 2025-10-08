#!/usr/bin/env bash
# exit on error
set -o errexit

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Create uploads directory
mkdir -p uploads

# Initialize database (creates tables)
python -c "from app.database import init_db; init_db()"

