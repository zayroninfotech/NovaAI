@echo off
echo === NovaAI Enterprise LLM Platform Setup (Windows) ===

if not exist .env (
    copy .env.example .env
    echo Created .env from .env.example - please update your settings
)

mkdir logs 2>nul
mkdir media 2>nul
mkdir chroma_db 2>nul
mkdir models 2>nul
mkdir staticfiles 2>nul

if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate.bat

pip install --upgrade pip
pip install -r requirements.txt

python manage.py makemigrations
python manage.py migrate

python manage.py shell -c "from apps.users.models import User; User.objects.create_superuser(email='admin@novaai.com', password='Admin@123', first_name='Admin', last_name='NovaAI') if not User.objects.filter(email='admin@novaai.com').exists() else print('Admin exists')"

python manage.py collectstatic --noinput

echo.
echo === Setup Complete ===
echo Run: python manage.py runserver
echo API Docs: http://localhost:8000/api/docs/
pause
