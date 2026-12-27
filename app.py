import os
import secrets
import hmac
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)
app.config.update(
    SECRET_KEY=os.getenv('SECRET_KEY', 'change-this-secret-key-before-deployment'),
    SQLALCHEMY_DATABASE_URI=os.getenv('DATABASE_URL', 'sqlite:///' + os.path.join(app.instance_path, 'hyperlink.db')),
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    MAX_CONTENT_LENGTH=2 * 1024 * 1024,
)
db = SQLAlchemy(app)

WHATSAPP_NUMBER = '9779847027539'
FACEBOOK_URL = 'https://www.facebook.com/hyperlinkbtl'

class Service(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(500), nullable=False)
    category = db.Column(db.String(80), nullable=False, default='General')
    icon = db.Column(db.String(60), nullable=False, default='fa-solid fa-circle-check')
    active = db.Column(db.Boolean, default=True, nullable=False)

class Inquiry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    service = db.Column(db.String(120), nullable=False)
    message = db.Column(db.String(1500), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    status = db.Column(db.String(30), default='New', nullable=False)

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

DEFAULT_SERVICES = [
    ('Photocopy', 'Fast and clear black & white photocopy service.', 'Printing', 'fa-solid fa-copy'),
    ('Document Printing', 'Print documents, PDFs and other files.', 'Printing', 'fa-solid fa-print'),
    ('Color Printing', 'Quality color printing for documents and materials.', 'Printing', 'fa-solid fa-palette'),
    ('Lamination', 'Protect important documents with lamination.', 'Document Services', 'fa-solid fa-id-card'),
    ('Police Report', 'Assistance with online police report applications.', 'Online Forms', 'fa-solid fa-shield-halved'),
    ('Driving License', 'Online driving license form and application assistance.', 'Online Forms', 'fa-solid fa-car'),
    ('Passport', 'Online passport application assistance.', 'Online Forms', 'fa-solid fa-passport'),
    ('Loksewa', 'Online Loksewa application and form assistance.', 'Online Forms', 'fa-solid fa-file-signature'),
    ('Urgent Photo', 'Urgent photo service for forms and documents.', 'Photo Services', 'fa-solid fa-camera'),
    ('Namaste SIM Card', 'Namaste SIM card availability and related assistance.', 'SIM Cards', 'fa-solid fa-sim-card'),
    ('Ncell SIM Card', 'Ncell SIM card availability and related assistance.', 'SIM Cards', 'fa-solid fa-sim-card'),
    ('Other Online Services', 'Support for many other online forms and digital services.', 'Online Forms', 'fa-solid fa-laptop'),
]

@app.context_processor
def inject_globals():
    return {'whatsapp_number': WHATSAPP_NUMBER, 'facebook_url': FACEBOOK_URL, 'logged_in': bool(session.get('admin_id'))}


@app.context_processor
def inject_csrf():
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_urlsafe(32)
    return {'csrf_token': session['_csrf_token']}

@app.before_request
def protect_post_requests():
    if request.method == 'POST':
        submitted = request.form.get('_csrf_token', '')
        expected = session.get('_csrf_token', '')
        if not expected or not hmac.compare_digest(submitted, expected):
            abort(400, description='Invalid or missing security token. Please reload the page and try again.')

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get('admin_id'):
            return redirect(url_for('admin_login', next=request.path))
        return fn(*args, **kwargs)
    return wrapper

@app.route('/')
def home():
    services = Service.query.filter_by(active=True).order_by(Service.category, Service.title).all()
    return render_template('index.html', services=services)

@app.route('/contact', methods=['POST'])
def contact():
    name = request.form.get('name', '').strip()
    phone = request.form.get('phone', '').strip()
    service = request.form.get('service', '').strip()
    message = request.form.get('message', '').strip()
    if not all([name, phone, service, message]):
        flash('कृपया सबै विवरण भर्नुहोस्।', 'error')
        return redirect(url_for('home') + '#contact')
    if len(name) > 120 or len(phone) > 30 or len(service) > 120 or len(message) > 1500:
        flash('कृपया छोटो र सही विवरण राख्नुहोस्।', 'error')
        return redirect(url_for('home') + '#contact')
    db.session.add(Inquiry(name=name, phone=phone, service=service, message=message))
    db.session.commit()
    flash('धन्यवाद! तपाईंको सन्देश प्राप्त भयो। हामी छिट्टै सम्पर्क गर्नेछौँ।', 'success')
    return redirect(url_for('home') + '#contact')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        admin = Admin.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password_hash, password):
            session.clear()
            session['admin_id'] = admin.id
            return redirect(request.args.get('next') or url_for('admin_dashboard'))
        flash('Username वा password मिलेन।', 'error')
    return render_template('login.html')

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('तपाईं logout हुनुभयो।', 'success')
    return redirect(url_for('home'))

@app.route('/admin')
@admin_required
def admin_dashboard():
    inquiries = Inquiry.query.order_by(Inquiry.created_at.desc()).all()
    services = Service.query.order_by(Service.category, Service.title).all()
    return render_template('admin.html', inquiries=inquiries, services=services)

@app.route('/admin/inquiry/<int:inquiry_id>/status', methods=['POST'])
@admin_required
def update_inquiry(inquiry_id):
    inquiry = db.get_or_404(Inquiry, inquiry_id)
    status = request.form.get('status')
    if status in ['New', 'In Progress', 'Completed']:
        inquiry.status = status
        db.session.commit()
        flash('Inquiry status update भयो।', 'success')
    return redirect(url_for('admin_dashboard') + '#inquiries')

@app.route('/admin/service/add', methods=['POST'])
@admin_required
def add_service():
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    category = request.form.get('category', 'General').strip()
    if title and description and len(title) <= 120 and len(description) <= 500:
        db.session.add(Service(title=title, description=description, category=category[:80], icon='fa-solid fa-circle-check'))
        db.session.commit()
        flash('नयाँ service थपियो।', 'success')
    else:
        flash('Service title र description सही राख्नुहोस्।', 'error')
    return redirect(url_for('admin_dashboard') + '#services')

@app.route('/admin/service/<int:service_id>/toggle', methods=['POST'])
@admin_required
def toggle_service(service_id):
    service = db.get_or_404(Service, service_id)
    service.active = not service.active
    db.session.commit()
    flash('Service visibility update भयो।', 'success')
    return redirect(url_for('admin_dashboard') + '#services')

@app.cli.command('init-db')
def init_db():
    """Create tables, seed services, and create the first admin account."""
    db.create_all()
    if Service.query.count() == 0:
        for title, description, category, icon in DEFAULT_SERVICES:
            db.session.add(Service(title=title, description=description, category=category, icon=icon))
    if Admin.query.count() == 0:
        username = os.getenv('ADMIN_USERNAME', 'admin')
        password = os.getenv('ADMIN_PASSWORD')
        if not password:
            raise SystemExit('Set ADMIN_PASSWORD in .env before running flask init-db')
        db.session.add(Admin(username=username, password_hash=generate_password_hash(password)))
    db.session.commit()
    print('Database initialized. Admin account is ready.')

if __name__ == '__main__':
    app.run(debug=os.getenv('FLASK_DEBUG', 'false').lower() == 'true')
