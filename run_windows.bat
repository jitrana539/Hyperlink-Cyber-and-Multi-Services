@echo off
python -m venv .venv
call .venv\Scripts\activate
python -m pip install -r requirements.txt
if not exist .env copy .env.example .env
echo Edit .env and set ADMIN_PASSWORD and SECRET_KEY before continuing.
pause
flask --app app init-db
flask --app app run
