#!/bin/bash
# NovaAI Quick Setup Script

set -e

echo "=== NovaAI Enterprise LLM Platform Setup ==="

# Copy env
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env from .env.example — please update your settings"
fi

# Create directories
mkdir -p logs media chroma_db models staticfiles

# Python venv
if [ ! -d "venv" ]; then
    python3.13 -m venv venv
fi
source venv/bin/activate

# Install deps
pip install --upgrade pip
pip install -r requirements.txt

# Database
python manage.py makemigrations
python manage.py migrate

# Create superuser
python manage.py shell -c "
from apps.users.models import User
import os
if not User.objects.filter(email='admin@novaai.com').exists():
    User.objects.create_superuser(
        email='admin@novaai.com',
        password='Admin@123',
        first_name='Admin',
        last_name='NovaAI',
    )
    print('Superuser created: admin@novaai.com / Admin@123')
else:
    print('Superuser already exists')
"

# Static files
python manage.py collectstatic --noinput

echo ""
echo "=== Setup Complete ==="
echo "Run: python manage.py runserver"
echo "API Docs: http://localhost:8000/api/docs/"
echo ""
echo "=== Ollama Setup (optional) ==="
echo "Install Ollama: https://ollama.com"
echo "Pull a model: ollama pull llama3"
echo "Start Ollama: ollama serve"
