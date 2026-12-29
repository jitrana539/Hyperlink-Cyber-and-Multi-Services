import os, secrets, hmac, smtplib, uuid
from datetime import datetime
from functools import wraps
from email.message import EmailMessage
from urllib.parse import urlparse
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, 'static', 'uploads')
os.makedirs(UPLOAD_DIR, exist_ok=True)
app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)
app.config.update(
    SECRET_KEY=os.getenv('SECRET_KEY', 'change-this-secret-key-before-deployment'),
    SQLALCHEMY_DATABASE_URI=os.getenv('DATABASE_URL', 'sqlite:///' + os.path.join(app.instance_path, 'hyperlink.db')),
    SQLALCHEMY_TRACK_MODIFICATIONS=False, MAX_CONTENT_LENGTH=5 * 1024 * 1024,
)
db = SQLAlchemy(app)
WHATSAPP_NUMBER = '9779847027539'
FACEBOOK_URL = 'https://www.facebook.com/hyperlinkbtl'
BUSINESS_EMAIL = 'hyperlink2world@gmail.com'
ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

class Service(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    slug = db.Column(db.String(140), unique=True, nullable=True)
    description = db.Column(db.String(500), nullable=False)
    details = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(80), nullable=False, default='General')
    icon = db.Column(db.String(60), nullable=False, default='fa-solid fa-circle-check')
    image = db.Column(db.String(255), nullable=True)
    title_ne = db.Column(db.String(120), nullable=True)
    description_ne = db.Column(db.String(500), nullable=True)
    details_ne = db.Column(db.Text, nullable=True)
    category_ne = db.Column(db.String(80), nullable=True)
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

class SiteSetting(db.Model):
    key = db.Column(db.String(80), primary_key=True)
    value = db.Column(db.Text, nullable=True)

class ChatConversation(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    visitor_name = db.Column(db.String(120), nullable=False, default='Website Visitor')
    visitor_phone = db.Column(db.String(30), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    is_closed = db.Column(db.Boolean, default=False, nullable=False)

class ChatMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.String(36), db.ForeignKey('chat_conversation.id'), nullable=False, index=True)
    sender = db.Column(db.String(10), nullable=False)  # visitor or admin
    body = db.Column(db.String(2000), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    read_by_admin = db.Column(db.Boolean, default=False, nullable=False)
    conversation = db.relationship('ChatConversation', backref=db.backref('messages', lazy=True, cascade='all, delete-orphan'))

DEFAULT_SERVICES = [
 ('Photocopy','Fast and clear black & white photocopy service.','Printing','fa-solid fa-copy','Black & white photocopy for documents, notes and forms.'),
 ('Document Printing','Print documents, PDFs and other files.','Printing','fa-solid fa-print','Document and PDF printing with convenient support.'),
 ('Color Printing','Quality color printing for documents and materials.','Printing','fa-solid fa-palette','Color printing for documents, graphics and other materials.'),
 ('Lamination','Protect important documents with lamination.','Document Services','fa-solid fa-id-card','Lamination service to help protect important documents.'),
 ('Police Report','Assistance with online police report applications.','Online Forms','fa-solid fa-shield-halved','Guidance and assistance with online police report applications.'),
 ('Driving License','Online driving license form and application assistance.','Online Forms','fa-solid fa-car','Assistance with online driving license application forms.'),
 ('Passport','Online passport application assistance.','Online Forms','fa-solid fa-passport','Assistance with passport application steps and online forms.'),
 ('Loksewa','Online Loksewa application and form assistance.','Online Forms','fa-solid fa-file-signature','Support with Loksewa online applications and forms.'),
 ('Urgent Photo','Urgent photo service for forms and documents.','Photo Services','fa-solid fa-camera','Urgent photo service for forms and official documents.'),
 ('Namaste SIM Card','Namaste SIM card availability and related assistance.','SIM Cards','fa-solid fa-sim-card','Ask us about Namaste SIM card availability and assistance.'),
 ('Ncell SIM Card','Ncell SIM card availability and related assistance.','SIM Cards','fa-solid fa-sim-card','Ask us about Ncell SIM card availability and assistance.'),
 ('Other Online Services','Support for many other online forms and digital services.','Online Forms','fa-solid fa-laptop','Contact us about other online forms and digital services.')
]
TRANSLATIONS = {
'en': {'home':'Home','about':'About Us','services':'Services','forms':'Online Forms','contact':'Contact','welcome':'WELCOME TO HYPERLINK','our_services':'Our Services','contact_us':'Contact Us','inquiry':'Send an Inquiry','name':'Your Name','phone':'Phone Number','needed':'Service Needed','message':'Message','submit':'Submit Inquiry','ask':'Ask about service','details':'View Details','back':'Back to Services','quick':'Quick Service','price':'Affordable Price','all_ages':'Service for All Ages','support':'Helpful Support','hero_title':'All Your Digital & Printing Needs In One Place.','hero_desc':'Fast, reliable and affordable photocopy, printing, online form and multi services for everyone.','explore':'Explore Our Services','chat':'Chat With Us','tagline':'Friendly service • Affordable price • Convenient support','about_heading':'Making everyday services simple.','about_visit':'Visit us for convenient support with document services, online forms, urgent photos and SIM cards.','get_touch':'Get in touch','offer':'WHAT WE OFFER','services_desc':'Useful services, friendly assistance and a convenient experience—all in one place.','online_support':'ONLINE APPLICATION SUPPORT','online_heading':'Need help with an online form?','online_desc':'We provide assistance with a range of online forms and application processes. Contact us to ask about the service you need.','ask_whatsapp':'Ask on WhatsApp','connect':'LET’S CONNECT','contact_desc':'Have a question or need a service? Send us a message or connect directly.','whatsapp_phone':'WhatsApp / Phone','chat_now':'Chat now','visit_page':'Visit page','location':'Location','choose_service':'Choose a service','other':'Other','placeholder_name':'Enter your name','placeholder_phone':'Your contact number','placeholder_message':'Tell us what you need...','privacy':'Your inquiry is stored securely for our team to respond.','find_us':'Find Us in Butwal','details_heading':'Service Details','details_note':'For service availability, requirements and current charges, please contact our team.','quick_links':'Quick Links','connect_us':'Connect With Us','trusted_footer':'Your trusted destination for printing, photocopy and digital services in Butwal.','admin_login':'Admin Login'},
'ne': {'home':'गृहपृष्ठ','about':'हाम्रो बारेमा','services':'सेवाहरू','forms':'अनलाइन फाराम','contact':'सम्पर्क','welcome':'हाइपरलिंकमा स्वागत छ','our_services':'हाम्रा सेवाहरू','contact_us':'हामीलाई सम्पर्क गर्नुहोस्','inquiry':'सेवाबारे जानकारी पठाउनुहोस्','name':'तपाईंको नाम','phone':'फोन नम्बर','needed':'आवश्यक सेवा','message':'सन्देश','submit':'सन्देश पठाउनुहोस्','ask':'सेवाबारे सोध्नुहोस्','details':'विस्तृत जानकारी','back':'सेवाहरूमा फर्कनुहोस्','quick':'छिटो सेवा','price':'उचित मूल्य','all_ages':'सबै उमेरका लागि सेवा','support':'सहयोगी सेवा','hero_title':'तपाईंका सबै डिजिटल र प्रिन्टिङ आवश्यकताको एउटै गन्तव्य।','hero_desc':'सबैका लागि छिटो, भरपर्दो र उचित मूल्यमा फोटोकपी, प्रिन्टिङ, अनलाइन फाराम तथा विविध सेवाहरू।','explore':'हाम्रा सेवाहरू हेर्नुहोस्','chat':'हामीसँग कुराकानी गर्नुहोस्','tagline':'मित्रवत सेवा • उचित मूल्य • सहज सहयोग','about_heading':'दैनिक आवश्यक सेवाहरूलाई सहज बनाउँदै।','about_visit':'कागजात सेवा, अनलाइन फाराम, तत्काल फोटो तथा सिमकार्डसम्बन्धी सहयोगका लागि हामीलाई भेट्नुहोस्।','get_touch':'सम्पर्क गर्नुहोस्','offer':'हामीले प्रदान गर्ने सेवाहरू','services_desc':'उपयोगी सेवाहरू, मित्रवत सहयोग र सहज अनुभव—सबै एउटै ठाउँमा।','online_support':'अनलाइन आवेदन सहयोग','online_heading':'अनलाइन फाराम भर्न सहयोग चाहिन्छ?','online_desc':'विभिन्न अनलाइन फाराम तथा आवेदन प्रक्रियामा हामी सहयोग गर्छौँ। आवश्यक सेवाबारे बुझ्न हामीलाई सम्पर्क गर्नुहोस्।','ask_whatsapp':'WhatsApp मा सोध्नुहोस्','connect':'हामीसँग जोडिनुहोस्','contact_desc':'केही सोध्नुछ वा सेवा चाहिएको छ? सन्देश पठाउनुहोस् वा सिधै सम्पर्क गर्नुहोस्।','whatsapp_phone':'WhatsApp / फोन','chat_now':'अहिले कुरा गर्नुहोस्','visit_page':'पेज हेर्नुहोस्','location':'ठेगाना','choose_service':'सेवा छान्नुहोस्','other':'अन्य','placeholder_name':'आफ्नो नाम लेख्नुहोस्','placeholder_phone':'सम्पर्क नम्बर लेख्नुहोस्','placeholder_message':'तपाईंलाई के सेवा चाहिएको हो लेख्नुहोस्...','privacy':'तपाईंको अनुरोध सुरक्षित रूपमा राखिनेछ र हामी सम्पर्क गर्नेछौँ।','find_us':'बुटवलमा हामीलाई भेट्नुहोस्','details_heading':'सेवाको विवरण','details_note':'सेवा उपलब्धता, आवश्यक कागजात र हालको शुल्कबारे हाम्रो टोलीसँग सम्पर्क गर्नुहोस्।','quick_links':'छिटो लिंकहरू','connect_us':'हामीसँग जोडिनुहोस्','trusted_footer':'बुटवलमा प्रिन्टिङ, फोटोकपी तथा डिजिटल सेवाका लागि तपाईंको भरपर्दो गन्तव्य।','admin_login':'एडमिन लगइन'}
}
SERVICE_NE = {
'Photocopy':('फोटोकपी','कागजातको सफा र स्पष्ट कालो तथा सेतो फोटोकपी सेवा।','प्रिन्टिङ','कागजात, नोट तथा फारामहरूको कालो तथा सेतो फोटोकपी।'),
'Document Printing':('कागजात प्रिन्टिङ','कागजात, PDF तथा अन्य फाइल प्रिन्ट गर्ने सेवा।','प्रिन्टिङ','कागजात तथा PDF फाइल प्रिन्ट गर्न सहज सहयोग।'),
'Color Printing':('रङ्गीन प्रिन्टिङ','कागजात तथा सामग्रीको गुणस्तरीय रङ्गीन प्रिन्ट।','प्रिन्टिङ','कागजात, ग्राफिक्स तथा अन्य सामग्रीको रङ्गीन प्रिन्टिङ।'),
'Lamination':('ल्यामिनेसन','महत्त्वपूर्ण कागजात सुरक्षित राख्न ल्यामिनेसन सेवा।','कागजात सेवा','महत्त्वपूर्ण कागजात सुरक्षित राख्न ल्यामिनेसन सेवा।'),
'Police Report':('प्रहरी रिपोर्ट','अनलाइन प्रहरी रिपोर्ट आवेदनमा सहयोग।','अनलाइन फाराम','अनलाइन प्रहरी रिपोर्ट आवेदन भर्न आवश्यक सहयोग।'),
'Driving License':('सवारी चालक अनुमतिपत्र','सवारी चालक अनुमतिपत्रको अनलाइन फाराममा सहयोग।','अनलाइन फाराम','सवारी चालक अनुमतिपत्रका अनलाइन आवेदन फाराममा सहयोग।'),
'Passport':('राहदानी','राहदानीको अनलाइन आवेदन प्रक्रियामा सहयोग।','अनलाइन फाराम','राहदानी आवेदनका चरण तथा अनलाइन फाराममा सहयोग।'),
'Loksewa':('लोकसेवा','लोकसेवा अनलाइन आवेदन तथा फाराम भर्न सहयोग।','अनलाइन फाराम','लोकसेवाका अनलाइन आवेदन तथा फाराममा सहयोग।'),
'Urgent Photo':('तत्काल फोटो','फाराम तथा कागजातका लागि तत्काल फोटो सेवा।','फोटो सेवा','फाराम तथा आधिकारिक कागजातका लागि तत्काल फोटो सेवा।'),
'Namaste SIM Card':('नेपाल टेलिकम सिमकार्ड','नेपाल टेलिकम सिमकार्ड उपलब्धता तथा सम्बन्धित सहयोग।','सिमकार्ड','नेपाल टेलिकम सिमकार्ड उपलब्धता तथा सहयोगबारे बुझ्नुहोस्।'),
'Ncell SIM Card':('एनसेल सिमकार्ड','एनसेल सिमकार्ड उपलब्धता तथा सम्बन्धित सहयोग।','सिमकार्ड','एनसेल सिमकार्ड उपलब्धता तथा सहयोगबारे बुझ्नुहोस्।'),
'Other Online Services':('अन्य अनलाइन सेवाहरू','अन्य विभिन्न अनलाइन फाराम तथा डिजिटल सेवामा सहयोग।','अनलाइन फाराम','अन्य अनलाइन फाराम तथा डिजिटल सेवाबारे हामीलाई सम्पर्क गर्नुहोस्।')}
DEFAULT_ABOUT_EN='Hyperlink Cyber and Multi Services is your local service point in Butwal, Rupandehi. From everyday photocopy and printing to important online applications, we help make your work easier.'
DEFAULT_ABOUT_NE='हाइपरलिंक साइबर एण्ड मल्टी सर्भिसेज बुटवल, रुपन्देहीमा रहेको तपाईंको भरपर्दो सेवा केन्द्र हो। फोटोकपी, प्रिन्टिङदेखि विभिन्न अनलाइन आवेदनसम्मका काममा हामी सहज सहयोग प्रदान गर्छौँ।'
DEFAULT_BANNER_EN='All Your Digital & Printing Needs In One Place.'
DEFAULT_BANNER_NE='तपाईंका सबै डिजिटल र प्रिन्टिङ आवश्यकताको एउटै गन्तव्य।'

def setting(key, default=''):
    row = db.session.get(SiteSetting, key)
    return row.value if row and row.value not in (None, '') else default
def localized_setting(key, lang, default=''):
    suffix = '_ne' if lang == 'ne' else '_en'
    return setting(key + suffix, default) or setting(key, default)
def service_value(service, field, lang):
    if lang == 'ne':
        translated = getattr(service, field + '_ne', None)
        if translated: return translated
    return getattr(service, field) or ''
def save_setting(key, value):
    row = db.session.get(SiteSetting, key)
    if row is None: row = SiteSetting(key=key); db.session.add(row)
    row.value = value
def slugify(value):
    import re
    value = re.sub(r'[^a-zA-Z0-9]+', '-', value.lower()).strip('-')
    return value or 'service'
def unique_slug(title, current_id=None):
    base, candidate, n = slugify(title), slugify(title), 2
    while True:
        found = Service.query.filter_by(slug=candidate).first()
        if not found or found.id == current_id: return candidate
        candidate = f'{base}-{n}'; n += 1
def upload_image(field):
    f = request.files.get(field)
    if not f or not f.filename: return None
    filename = secure_filename(f.filename)
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    if ext not in ALLOWED_IMAGE_EXTENSIONS: raise ValueError('Image must be PNG, JPG, JPEG or WEBP.')
    name = f'{uuid.uuid4().hex}.{ext}'
    f.save(os.path.join(UPLOAD_DIR, name))
    return 'uploads/' + name
def send_inquiry_email(inquiry):
    host = os.getenv('MAIL_SERVER')
    user = os.getenv('MAIL_USERNAME')
    password = os.getenv('MAIL_PASSWORD')
    if not all([host, user, password]): app.logger.warning('Email notification not sent: configure MAIL_SERVER, MAIL_USERNAME and MAIL_PASSWORD.'); return False
    msg = EmailMessage()
    msg['Subject'] = f'New website inquiry: {inquiry.service}'
    msg['From'] = os.getenv('MAIL_DEFAULT_SENDER', user)
    msg['To'] = os.getenv('INQUIRY_EMAIL', BUSINESS_EMAIL)
    msg.set_content(f'New inquiry from Hyperlink website\n\nName: {inquiry.name}\nPhone: {inquiry.phone}\nService: {inquiry.service}\nMessage: {inquiry.message}\nReceived: {inquiry.created_at}')
    try:
        port = int(os.getenv('MAIL_PORT', '465'))
        if os.getenv('MAIL_USE_TLS', 'false').lower() == 'true':
            with smtplib.SMTP(host, port, timeout=15) as server:
                server.starttls(); server.login(user, password); server.send_message(msg)
        else:
            with smtplib.SMTP_SSL(host, port, timeout=15) as server:
                server.login(user, password); server.send_message(msg)
        return True
    except Exception:
        app.logger.exception('Could not send inquiry notification email')
        return False

@app.context_processor
def inject_globals():
    lang = session.get('lang', 'en')
    return {'whatsapp_number': WHATSAPP_NUMBER, 'facebook_url': FACEBOOK_URL, 'business_email': BUSINESS_EMAIL,
            'logged_in': bool(session.get('admin_id')), 'lang': lang, 't': TRANSLATIONS.get(lang, TRANSLATIONS['en']),
            'site_logo': setting('logo_path', 'img_logo.jpg'), 'site_banner': setting('banner_path', ''),
            'site_title': setting('site_title', 'Hyperlink Cyber & Multi Services | Butwal'),
            'site_description': setting('site_description_ne' if lang == 'ne' else 'site_description_en', setting('site_description', 'बुटवलमा फोटोकपी, प्रिन्टिङ, अनलाइन फाराम, ल्यामिनेसन तथा फोटो सेवा।' if lang == 'ne' else 'Photocopy, printing, online forms, lamination and urgent photo services in Butwal, Rupandehi.')), 'setting': setting, 'localized_setting': localized_setting, 'sv': service_value, 'DEFAULT_ABOUT_EN': DEFAULT_ABOUT_EN, 'DEFAULT_ABOUT_NE': DEFAULT_ABOUT_NE}
@app.context_processor
def inject_csrf():
    if '_csrf_token' not in session: session['_csrf_token'] = secrets.token_urlsafe(32)
    return {'csrf_token': session['_csrf_token']}
@app.before_request
def protect_post_requests():
    if request.method == 'POST':
        submitted = request.form.get('_csrf_token', '') or request.headers.get('X-CSRF-Token', '')
        expected = session.get('_csrf_token', '')
        if not expected or not hmac.compare_digest(submitted, expected):
            abort(400, description='Invalid or missing security token. Please reload the page and try again.')
def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get('admin_id'): return redirect(url_for('admin_login', next=request.path))
        return fn(*args, **kwargs)
    return wrapper

@app.route('/language/<lang>')
def set_language(lang):
    if lang not in ('en','ne'): abort(404)
    session['lang'] = lang
    ref = request.referrer or ''
    return redirect(ref if urlparse(ref).netloc == request.host else url_for('home'))

@app.route('/')
def home():
    services = Service.query.filter_by(active=True).order_by(Service.category, Service.title).all()
    return render_template('index.html', services=services)

@app.route('/service/<slug>')
def service_detail(slug):
    service = Service.query.filter_by(slug=slug, active=True).first_or_404()
    return render_template('service_detail.html', service=service)

@app.route('/contact', methods=['POST'])
def contact():
    name=request.form.get('name','').strip(); phone=request.form.get('phone','').strip()
    service=request.form.get('service','').strip(); message=request.form.get('message','').strip()
    if not all([name,phone,service,message]) or len(name)>120 or len(phone)>30 or len(service)>120 or len(message)>1500:
        flash('कृपया सबै विवरण सही रूपमा भर्नुहोस्।','error'); return redirect(url_for('home')+'#contact')
    inquiry=Inquiry(name=name,phone=phone,service=service,message=message); db.session.add(inquiry); db.session.commit()
    send_inquiry_email(inquiry)
    flash('धन्यवाद! तपाईंको सन्देश प्राप्त भयो। हामी छिट्टै सम्पर्क गर्नेछौँ।','success')
    return redirect(url_for('home')+'#contact')

@app.route('/contact-page')
def contact_page(): return render_template('contact.html')

@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method=='POST':
        admin=Admin.query.filter_by(username=request.form.get('username','').strip()).first()
        if admin and check_password_hash(admin.password_hash,request.form.get('password','')):
            session.clear(); session['admin_id']=admin.id; return redirect(request.args.get('next') or url_for('admin_dashboard'))
        flash('Username वा password मिलेन।','error')
    return render_template('login.html')
@app.route('/admin/logout')
def admin_logout(): session.clear(); flash('तपाईं logout हुनुभयो।','success'); return redirect(url_for('home'))
@app.route('/admin')
@admin_required
def admin_dashboard():
    conversations = ChatConversation.query.order_by(ChatConversation.updated_at.desc()).all()
    unread_chats = ChatMessage.query.filter_by(sender='visitor', read_by_admin=False).count()
    return render_template('admin.html', inquiries=Inquiry.query.order_by(Inquiry.created_at.desc()).all(),
                           services=Service.query.order_by(Service.category,Service.title).all(),
                           conversations=conversations, unread_chats=unread_chats)

@app.route('/admin/change-password', methods=['POST'])
@admin_required
def admin_change_password():
    admin = db.session.get(Admin, session.get('admin_id'))
    if admin is None:
        session.clear()
        flash('कृपया फेरि लगइन गर्नुहोस्।', 'error')
        return redirect(url_for('admin_login'))
    current = request.form.get('current_password', '')
    new_password = request.form.get('new_password', '')
    confirm = request.form.get('confirm_password', '')
    if not check_password_hash(admin.password_hash, current):
        flash('हालको password मिलेन।', 'error')
    elif len(new_password) < 10:
        flash('नयाँ password कम्तीमा १० अक्षरको हुनुपर्छ।', 'error')
    elif new_password != confirm:
        flash('नयाँ password र confirm password मिलेनन्।', 'error')
    elif check_password_hash(admin.password_hash, new_password):
        flash('नयाँ password पुरानै password भन्दा फरक राख्नुहोस्।', 'error')
    else:
        admin.password_hash = generate_password_hash(new_password)
        db.session.commit()
        flash('Admin password सफलतापूर्वक परिवर्तन भयो।', 'success')
    return redirect(url_for('admin_dashboard') + '#security')

@app.route('/chat/start', methods=['POST'])
def chat_start():
    data=request.get_json(silent=True) or {}
    name=(data.get('name') or 'Website Visitor').strip()[:120]
    phone=(data.get('phone') or '').strip()[:30]
    chat_id=session.get('chat_conversation_id')
    conversation=db.session.get(ChatConversation,chat_id) if chat_id else None
    if conversation is None or conversation.is_closed:
        conversation=ChatConversation(visitor_name=name or 'Website Visitor', visitor_phone=phone)
        db.session.add(conversation); db.session.commit()
        session['chat_conversation_id']=conversation.id
    else:
        if name and name != 'Website Visitor': conversation.visitor_name=name
        if phone: conversation.visitor_phone=phone
        db.session.commit()
    return {'conversation_id':conversation.id}

@app.route('/chat/messages', methods=['GET','POST'])
def chat_messages():
    chat_id=session.get('chat_conversation_id')
    conversation=db.session.get(ChatConversation,chat_id) if chat_id else None
    if not conversation: return {'error':'Start a chat first.'}, 404
    if request.method=='POST':
        data=request.get_json(silent=True) or {}
        body=(data.get('message') or '').strip()
        if not body or len(body)>2000: return {'error':'Message must be 1–2000 characters.'}, 400
        db.session.add(ChatMessage(conversation_id=conversation.id,sender='visitor',body=body))
        conversation.updated_at=datetime.utcnow(); db.session.commit()
    messages=ChatMessage.query.filter_by(conversation_id=conversation.id).order_by(ChatMessage.id.asc()).all()
    return {'messages':[{'id':m.id,'sender':m.sender,'body':m.body,'time':m.created_at.strftime('%H:%M')} for m in messages]}

@app.route('/admin/chat/conversations')
@admin_required
def admin_chat_conversations():
    rows=ChatConversation.query.order_by(ChatConversation.updated_at.desc()).all()
    return {'conversations':[{'id':c.id,'name':c.visitor_name,'phone':c.visitor_phone or '',
        'closed':c.is_closed,'unread':ChatMessage.query.filter_by(conversation_id=c.id,sender='visitor',read_by_admin=False).count(),
        'last_message':(ChatMessage.query.filter_by(conversation_id=c.id).order_by(ChatMessage.id.desc()).first().body if c.messages else ''),
        'updated':c.updated_at.strftime('%Y-%m-%d %H:%M')} for c in rows]}

@app.route('/admin/chat/<conversation_id>/messages', methods=['GET','POST'])
@admin_required
def admin_chat_messages(conversation_id):
    conversation=db.get_or_404(ChatConversation,conversation_id)
    if request.method=='POST':
        data=request.get_json(silent=True) or {}
        body=(data.get('message') or '').strip()
        if not body or len(body)>2000: return {'error':'Message must be 1–2000 characters.'}, 400
        db.session.add(ChatMessage(conversation_id=conversation.id,sender='admin',body=body))
        conversation.updated_at=datetime.utcnow(); db.session.commit()
    ChatMessage.query.filter_by(conversation_id=conversation.id,sender='visitor',read_by_admin=False).update({'read_by_admin':True})
    db.session.commit()
    messages=ChatMessage.query.filter_by(conversation_id=conversation.id).order_by(ChatMessage.id.asc()).all()
    return {'messages':[{'id':m.id,'sender':m.sender,'body':m.body,'time':m.created_at.strftime('%H:%M')} for m in messages]}

@app.route('/admin/chat/<conversation_id>/close', methods=['POST'])
@admin_required
def admin_close_chat(conversation_id):
    conversation=db.get_or_404(ChatConversation,conversation_id)
    conversation.is_closed=True; db.session.commit()
    return {'ok':True}
@app.route('/admin/inquiry/<int:inquiry_id>/status',methods=['POST'])
@admin_required
def update_inquiry(inquiry_id):
    item=db.get_or_404(Inquiry,inquiry_id); status=request.form.get('status')
    if status in ['New','In Progress','Completed']: item.status=status; db.session.commit()
    return redirect(url_for('admin_dashboard')+'#inquiries')
@app.route('/admin/service/add',methods=['POST'])
@admin_required
def add_service():
    title=request.form.get('title','').strip(); desc=request.form.get('description','').strip()
    if not title or not desc: flash('Service title र description आवश्यक छ।','error'); return redirect(url_for('admin_dashboard')+'#services')
    try: image=upload_image('image')
    except ValueError as e: flash(str(e),'error'); return redirect(url_for('admin_dashboard')+'#services')
    item=Service(title=title[:120],slug=unique_slug(title),description=desc[:500],details=request.form.get('details','').strip(),
                 category=request.form.get('category','General')[:80],icon=request.form.get('icon','fa-solid fa-circle-check')[:60],image=image, title_ne=request.form.get('title_ne','').strip()[:120], description_ne=request.form.get('description_ne','').strip()[:500], details_ne=request.form.get('details_ne','').strip(), category_ne=request.form.get('category_ne','').strip()[:80])
    db.session.add(item); db.session.commit(); flash('नयाँ Service थपियो।','success')
    return redirect(url_for('admin_dashboard')+'#services')
@app.route('/admin/service/<int:service_id>/edit',methods=['POST'])
@admin_required
def edit_service(service_id):
    item=db.get_or_404(Service,service_id); title=request.form.get('title','').strip()
    if not title: flash('Service title आवश्यक छ।','error'); return redirect(url_for('admin_dashboard')+'#services')
    try: new_image=upload_image('image')
    except ValueError as e: flash(str(e),'error'); return redirect(url_for('admin_dashboard')+'#services')
    item.title=title[:120]; item.slug=unique_slug(title,item.id); item.description=request.form.get('description','')[:500]
    item.details=request.form.get('details',''); item.category=request.form.get('category','General')[:80]
    item.icon=request.form.get('icon','fa-solid fa-circle-check')[:60]
    item.title_ne=request.form.get('title_ne','').strip()[:120]; item.description_ne=request.form.get('description_ne','').strip()[:500]
    item.details_ne=request.form.get('details_ne','').strip(); item.category_ne=request.form.get('category_ne','').strip()[:80]
    if new_image: item.image=new_image
    db.session.commit(); flash('Service update भयो।','success')
    return redirect(url_for('admin_dashboard')+'#services')
@app.route('/admin/service/<int:service_id>/delete',methods=['POST'])
@admin_required
def delete_service(service_id):
    item=db.get_or_404(Service,service_id)
    if item.image:
        try: os.remove(os.path.join(BASE_DIR,'static',item.image))
        except OSError: pass
    db.session.delete(item); db.session.commit(); flash('Service delete भयो।','success')
    return redirect(url_for('admin_dashboard')+'#services')
@app.route('/admin/service/<int:service_id>/toggle',methods=['POST'])
@admin_required
def toggle_service(service_id):
    item=db.get_or_404(Service,service_id); item.active=not item.active; db.session.commit()
    return redirect(url_for('admin_dashboard')+'#services')

@app.route('/admin/settings',methods=['POST'])
@admin_required
def update_settings():
    for key in ['site_title','site_description','map_embed_url','about_text_en','about_text_ne','banner_text_en','banner_text_ne','site_description_en','site_description_ne']:
        save_setting(key,request.form.get(key,'').strip())
    try:
        logo=upload_image('logo'); banner=upload_image('banner')
    except ValueError as e: flash(str(e),'error'); return redirect(url_for('admin_dashboard')+'#settings')
    if logo: save_setting('logo_path',logo)
    if banner: save_setting('banner_path',banner)
    db.session.commit(); flash('Website content/settings update भयो।','success')
    return redirect(url_for('admin_dashboard')+'#settings')

@app.route('/robots.txt')
def robots():
    return app.response_class("User-agent: *\nAllow: /\nSitemap: " + request.url_root.rstrip('/') + "/sitemap.xml\n",mimetype='text/plain')
@app.route('/sitemap.xml')
def sitemap():
    urls=[url_for('home',_external=True),url_for('contact_page',_external=True)]
    urls += [url_for('service_detail',slug=s.slug,_external=True) for s in Service.query.filter_by(active=True).all() if s.slug]
    xml='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{u}</loc></url>' for u in urls) + '</urlset>'
    return app.response_class(xml,mimetype='application/xml')

@app.cli.command('init-db')
def init_db():
    db.create_all()
    # Add columns when upgrading an existing Version 01 SQLite database.
    if 'sqlite' in app.config['SQLALCHEMY_DATABASE_URI']:
        from sqlalchemy import inspect, text
        cols={c['name'] for c in inspect(db.engine).get_columns('service')}
        with db.engine.begin() as conn:
            if 'slug' not in cols: conn.execute(text('ALTER TABLE service ADD COLUMN slug VARCHAR(140)'))
            if 'details' not in cols: conn.execute(text('ALTER TABLE service ADD COLUMN details TEXT'))
            if 'image' not in cols: conn.execute(text('ALTER TABLE service ADD COLUMN image VARCHAR(255)'))
            for col, typ in [('title_ne','VARCHAR(120)'),('description_ne','VARCHAR(500)'),('details_ne','TEXT'),('category_ne','VARCHAR(80)')]:
                if col not in cols: conn.execute(text(f'ALTER TABLE service ADD COLUMN {col} {typ}'))
    if Service.query.count()==0:
        for title,desc,cat,icon,details in DEFAULT_SERVICES:
            ne_title,ne_desc,ne_cat,ne_details=SERVICE_NE.get(title,('', '', '', ''))
            db.session.add(Service(title=title,slug=unique_slug(title),description=desc,details=details,category=cat,icon=icon,title_ne=ne_title,description_ne=ne_desc,details_ne=ne_details,category_ne=ne_cat))
    else:
        for s in Service.query.all():
            if not s.slug: s.slug=unique_slug(s.title,s.id)
            if not s.details: s.details=s.description
            if s.title in SERVICE_NE and not s.title_ne:
                s.title_ne,s.description_ne,s.category_ne,s.details_ne=SERVICE_NE[s.title]
    # Carry forward legacy Version 01/02 content into the English fields when available.
    for legacy,new_key in [('about_text','about_text_en'),('banner_text','banner_text_en'),('site_description','site_description_en')]:
        old=db.session.get(SiteSetting,legacy); new=db.session.get(SiteSetting,new_key)
        if old and old.value and not new: save_setting(new_key,old.value)
    defaults={'about_text_en':DEFAULT_ABOUT_EN,'about_text_ne':DEFAULT_ABOUT_NE,'banner_text_en':DEFAULT_BANNER_EN,'banner_text_ne':DEFAULT_BANNER_NE,'site_description_en':'Photocopy, printing, online forms, lamination and urgent photo services in Butwal, Rupandehi.','site_description_ne':'बुटवलमा फोटोकपी, प्रिन्टिङ, अनलाइन फाराम, ल्यामिनेसन तथा तत्काल फोटो सेवा।','map_embed_url':'https://www.google.com/maps?q=Jyoti+Path,+Butwal-6,+Rupandehi,+Nepal&output=embed'}
    for key,value in defaults.items():
        if not db.session.get(SiteSetting,key): save_setting(key,value)
    db.session.commit()
    if Admin.query.count()==0:
        password=os.getenv('ADMIN_PASSWORD')
        if not password: raise SystemExit('Set ADMIN_PASSWORD in .env before running flask init-db')
        db.session.add(Admin(username=os.getenv('ADMIN_USERNAME','admin'),password_hash=generate_password_hash(password)))
    db.session.commit()
    print('Database initialized/upgraded. Existing inquiries and admin accounts are preserved.')

if __name__=='__main__': app.run(debug=os.getenv('FLASK_DEBUG','false').lower()=='true')
