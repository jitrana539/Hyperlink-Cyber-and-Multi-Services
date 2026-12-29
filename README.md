# Hyperlink Cyber & Multi Services — Website Version 02

Flask website with SQLite, bilingual UI, individual service pages, admin content management, image uploads, email notifications, WhatsApp links, responsive layout and SEO endpoints.

## Windows setup
1. Extract the ZIP.
2. Open terminal in `hyperlink_website_updated`.
3. Create and activate an environment:
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   Copy-Item .env.example .env
   ```
4. Edit `.env`: create a long random `SECRET_KEY` and a strong `ADMIN_PASSWORD`. For Gmail notifications, turn on 2-Step Verification and create a Google App Password. Put that App Password in `MAIL_PASSWORD`; do not use your normal Gmail password.
5. Initialize/upgrade database:
   ```powershell
   flask --app app init-db
   ```
   This creates new tables/columns while preserving existing inquiries and admin records for the Version 01 SQLite database.
6. Run:
   ```powershell
   flask --app app run
   ```
7. Open `http://127.0.0.1:5000` and Admin at `http://127.0.0.1:5000/admin/login`.

## Admin capabilities
- Add, edit, hide/show and delete services.
- Add service details and image (PNG/JPG/JPEG/WEBP, max 5 MB).
- Change site title, SEO description, about text, logo and banner.
- Change Google Maps embed URL.
- Review inquiries and update status.
- Live Chat: visitors can start a chat from the website; admins can reply from the Dashboard inbox. Messages are stored in the same database and refreshed automatically.

## Live Chat
The visitor chat launcher appears on public pages. Visitors may optionally enter a name and phone number, then send messages. Admins can open **Live Chat** in `/admin` to view conversations and reply. The interface refreshes automatically using short polling; it does not require a separate chat provider. Run `flask --app app init-db` after updating so the new chat tables are created.

## Language
Use the EN/नेपाली switch in the top navigation. Core navigation and interface labels are translated; business service descriptions and admin-entered content are maintained as entered.

## Email notification
The inquiry form stores the message in the database first. It then attempts an SMTP email to `INQUIRY_EMAIL` (default hyperlink2world@gmail.com). Configure SMTP environment variables in `.env`. Email delivery requires valid SMTP credentials and network access; test before production. Gmail requires an App Password, not the account password.

## SEO
- `/sitemap.xml` dynamically lists home, contact and active service pages.
- `/robots.txt` points crawlers to the sitemap.
- Meta description, canonical and Open Graph basics are included.
After publishing, submit `https://YOUR-DOMAIN/sitemap.xml` in Google Search Console. Indexing is not guaranteed.

## Hosting and domain
This ZIP does not purchase a domain or deploy the site automatically. Deploy the Flask app to a Python-capable host, set environment variables, enable HTTPS, configure persistent database/storage and backups, then point your domain DNS records to the host according to its instructions. For production, use PostgreSQL or another persistent database and persistent media storage; do not rely on an ephemeral local SQLite filesystem for customer inquiries.

## Before launch
- Verify exact business address and Google Maps pin.
- Configure SMTP and test a real inquiry.
- Replace default admin password and secret key.
- Configure domain, HTTPS, database backups and persistent uploaded-image storage.
- Add privacy notice and confirm all services, prices and operating details.
