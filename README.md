# Hyperlink Cyber and Multi Services Website

A responsive Flask web application for Hyperlink Cyber and Multi Services, Butwal, Rupandehi.

## Features
- Responsive business website with the supplied official logo and blue/white/red branding.
- Services section seeded with photocopy, document printing, color printing, lamination, police report, driving license, passport, Loksewa, urgent photo, Namaste SIM, Ncell SIM and other online services.
- WhatsApp contact links for **9847027539** and Facebook link to https://www.facebook.com/hyperlinkbtl.
- Inquiry form stores customer messages in SQLite.
- Admin login and dashboard to view inquiries, update their status, add services and hide/show services.

## Requirements
- Python 3.10 or newer
- pip

## Setup (Windows 11)
Open Command Prompt or PowerShell in this folder:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env`. Set a long random `SECRET_KEY` and a strong `ADMIN_PASSWORD`. Then initialize the database:

```powershell
flask --app app init-db
flask --app app run
```

Open http://127.0.0.1:5000 in your browser.

Admin page: http://127.0.0.1:5000/admin/login
Use the username/password configured in `.env`.

## Setup (macOS / Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env: set SECRET_KEY and ADMIN_PASSWORD
flask --app app init-db
flask --app app run
```

## Database
SQLite database is created at `instance/hyperlink.db`. Tables: `service`, `inquiry`, `admin`.

## Before publishing online
- Change `SECRET_KEY` and use a strong admin password.
- Set `FLASK_DEBUG=false`.
- Deploy behind HTTPS using a production WSGI server (for example Gunicorn on Linux or Waitress on Windows).
- Configure a production database and regular backups for customer inquiries.
- Add rate limiting and a clear privacy notice before accepting public traffic at scale. (POST forms already include a session-based CSRF token.)
- Confirm service availability, business hours and exact street address before publishing those details.

The contact form is an inquiry form; it does not submit government applications on behalf of visitors.
