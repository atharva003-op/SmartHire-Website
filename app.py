import os, re
from datetime import datetime
from pathlib import Path
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from sqlalchemy import UniqueConstraint
from pypdf import PdfReader
from docx import Document
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
UPLOAD_DIR = Path(os.environ.get("UPLOAD_FOLDER", ROOT / "uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-before-deployment")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
db_url = os.environ.get("DATABASE_URL", "sqlite:///" + str(ROOT / "smarthire.db"))
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
if db_url.startswith("mysql://"):
    db_url = db_url.replace("mysql://", "mysql+pymysql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

COMPANY_DATA = {
    "Google": ["Software Development", "Artificial Intelligence / ML", "Cloud Computing", "Data Analytics"],
    "Microsoft": ["Full Stack Development", "Azure Cloud", "Cybersecurity", "Artificial Intelligence / ML"],
    "Amazon": ["Backend Development", "Cloud Computing", "Data Science", "DevOps"],
    "Infosys": ["Java Development", "Python Development", "Data Analytics", "Software Testing"],
    "TCS": ["Web Development", "Artificial Intelligence / ML", "Database Management", "Cybersecurity"],
    "Accenture": ["Cloud Engineering", "Full Stack Development", "Data Science", "Cybersecurity"],
    "IBM": ["Artificial Intelligence / ML", "Cloud Computing", "Data Engineering", "Cybersecurity"],
}
DOMAIN_SKILLS = {
    "Software Development": ["python", "java", "c++", "data structures", "algorithms", "git", "oop", "problem solving"],
    "Artificial Intelligence / ML": ["python", "machine learning", "deep learning", "pandas", "numpy", "scikit-learn", "tensorflow", "data analysis"],
    "Cloud Computing": ["aws", "azure", "gcp", "docker", "kubernetes", "linux", "networking", "cloud"],
    "Data Analytics": ["sql", "python", "excel", "power bi", "tableau", "pandas", "statistics", "visualization"],
    "Full Stack Development": ["html", "css", "javascript", "react", "node", "python", "flask", "sql", "api"],
    "Azure Cloud": ["azure", "cloud", "linux", "networking", "docker", "devops", "security"],
    "Cybersecurity": ["networking", "linux", "security", "cryptography", "penetration testing", "python", "siem"],
    "Backend Development": ["python", "java", "node", "api", "sql", "database", "flask", "django", "authentication"],
    "Data Science": ["python", "machine learning", "statistics", "sql", "pandas", "numpy", "visualization"],
    "DevOps": ["linux", "docker", "kubernetes", "ci/cd", "git", "aws", "azure", "automation"],
    "Java Development": ["java", "spring", "sql", "oop", "data structures", "rest api", "git"],
    "Python Development": ["python", "flask", "django", "sql", "api", "git", "oop"],
    "Software Testing": ["testing", "selenium", "java", "python", "automation", "api testing", "jira"],
    "Database Management": ["sql", "mysql", "postgresql", "database", "normalization", "mongodb", "queries"],
    "Cloud Engineering": ["aws", "azure", "gcp", "docker", "kubernetes", "linux", "terraform"],
    "Data Engineering": ["python", "sql", "etl", "spark", "hadoop", "data pipeline", "aws"],
}

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Company(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    domains = db.relationship("Domain", backref="company", cascade="all, delete-orphan")

class Domain(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"), nullable=False)
    __table_args__ = (UniqueConstraint("name", "company_id", name="uq_company_domain"),)

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fresher_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"), nullable=False)
    domain_id = db.Column(db.Integer, db.ForeignKey("domain.id"), nullable=False)
    resume_filename = db.Column(db.String(255), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    matched_skills = db.Column(db.Text, default="")
    missing_skills = db.Column(db.Text, default="")
    status = db.Column(db.String(30), default="Under Review")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    fresher = db.relationship("User", foreign_keys=[fresher_id])
    company = db.relationship("Company")
    domain = db.relationship("Domain")
    __table_args__ = (UniqueConstraint("fresher_id", "company_id", "domain_id", name="uq_fresher_company_domain"),)


LEARNING_TIPS = {
    "python": "Learn Python fundamentals, functions, file handling and build a small automation project.",
    "java": "Practice Java OOP, collections and exception handling; build a console-based application.",
    "javascript": "Learn modern JavaScript, DOM manipulation, async/await and build an interactive web page.",
    "html": "Study semantic HTML, forms and accessibility; create a multi-page portfolio.",
    "css": "Practice Flexbox, Grid, responsive layouts and reusable styling.",
    "react": "Learn components, props, state and hooks; build a small task tracker.",
    "sql": "Practice SELECT, JOIN, GROUP BY and subqueries using a sample database.",
    "mysql": "Learn schema design, joins, indexes and CRUD operations in MySQL.",
    "data structures": "Practice arrays, linked lists, stacks, queues, trees and hash maps.",
    "algorithms": "Study searching, sorting, recursion and time complexity; solve beginner problems.",
    "machine learning": "Learn regression, classification, model evaluation and build a small prediction project.",
    "deep learning": "Start with neural-network basics, tensors and a beginner image-classification exercise.",
    "pandas": "Practice loading, cleaning, filtering and grouping datasets with Pandas.",
    "numpy": "Learn arrays, indexing, vectorized operations and numerical calculations.",
    "scikit-learn": "Practice preprocessing, train/test splits and common classification models.",
    "tensorflow": "Follow a beginner neural-network tutorial and train a small model.",
    "aws": "Learn core AWS services and deploy a simple static or backend application.",
    "azure": "Explore Azure fundamentals, compute, storage and identity services.",
    "gcp": "Learn Google Cloud fundamentals and deploy a simple application.",
    "docker": "Learn images, containers, Dockerfiles and containerize a small app.",
    "kubernetes": "Understand pods, deployments and services; practice with a local learning cluster.",
    "linux": "Practice shell commands, file permissions, processes and basic scripting.",
    "networking": "Study IP addressing, DNS, HTTP/HTTPS, routing and common network tools.",
    "git": "Practice commits, branches, merges and pull requests on a small GitHub project.",
    "power bi": "Learn data import, Power Query and basic dashboards using a sample dataset.",
    "tableau": "Build a simple interactive dashboard from a public dataset.",
    "excel": "Practice formulas, lookup functions, pivot tables and charts.",
    "statistics": "Revise descriptive statistics, probability, distributions and hypothesis testing.",
    "node": "Learn Node.js, npm, routing and build a small REST API.",
    "flask": "Practice routes, templates, forms and database integration in a small Flask app.",
    "api": "Learn REST concepts, HTTP methods and JSON; build and test a small API.",
    "oop": "Practice encapsulation, inheritance, polymorphism and abstraction with small programs.",
    "problem solving": "Solve a few beginner programming challenges each week and explain your approach.",
    "testing": "Learn test cases, assertions and unit testing; test a small application.",
    "selenium": "Automate a simple browser workflow and learn selectors and waits.",
    "security": "Study authentication, access control, common web vulnerabilities and safe coding."
}

def seed_data():
    for company_name, domains in COMPANY_DATA.items():
        company = Company.query.filter_by(name=company_name).first()
        if not company:
            company = Company(name=company_name)
            db.session.add(company)
            db.session.flush()
        for domain_name in domains:
            if not Domain.query.filter_by(name=domain_name, company_id=company.id).first():
                db.session.add(Domain(name=domain_name, company_id=company.id))
    db.session.commit()

def login_required(role=None):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                flash("Please log in to continue.", "warning")
                return redirect(url_for("home"))
            if role and session.get("role") != role:
                abort(403)
            return fn(*args, **kwargs)
        return wrapped
    return decorator

def extract_resume_text(path):
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if suffix == ".docx":
        doc = Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)
    return ""

def evaluate_resume(text, domain_name):
    normalized = re.sub(r"\s+", " ", text.lower())
    skills = DOMAIN_SKILLS.get(domain_name, ["communication", "python", "sql", "teamwork"])
    matched = [skill for skill in skills if skill.lower() in normalized]
    missing = [skill for skill in skills if skill.lower() not in normalized]
    skill_score = round((len(matched) / max(len(skills), 1)) * 75)
    project_score = 10 if any(k in normalized for k in ["project", "developed", "built", "implemented"]) else 0
    education_score = 10 if any(k in normalized for k in ["bachelor", "b.e", "b.tech", "btech", "degree", "computer science", "engineering"]) else 0
    completeness_score = 5 if len(text.strip()) >= 500 else (2 if len(text.strip()) >= 150 else 0)
    score = min(100, skill_score + project_score + education_score + completeness_score)
    return score, matched, missing

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/health")
@app.route("/api/health")
def health():
    return {"success": True, "service": "SmartHire", "status": "healthy"}

@app.route("/signup/<role>", methods=["GET", "POST"])
def signup(role):
    if role not in ("fresher", "hr"):
        abort(404)
    companies = Company.query.order_by(Company.name).all()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        company_id = request.form.get("company_id") if role == "hr" else None
        if not name or not email or len(password) < 8:
            flash("Enter your name, a valid email and a password of at least 8 characters.", "danger")
            return render_template("signup.html", role=role, companies=companies)
        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists. Please log in.", "warning")
            return redirect(url_for("login", role=role))
        if role == "hr" and (not company_id or not Company.query.get(int(company_id))):
            flash("Please select your company.", "danger")
            return render_template("signup.html", role=role, companies=companies)
        user = User(name=name, email=email, password_hash=generate_password_hash(password),
                    role=role, company_id=int(company_id) if company_id else None)
        db.session.add(user); db.session.commit()
        session.update(user_id=user.id, name=user.name, role=user.role, company_id=user.company_id)
        flash("Your account has been created successfully.", "success")
        return redirect(url_for("dashboard"))
    return render_template("signup.html", role=role, companies=companies)

@app.route("/login/<role>", methods=["GET", "POST"])
def login(role):
    if role not in ("fresher", "hr"):
        abort(404)
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email, role=role).first()
        if not user or not check_password_hash(user.password_hash, password):
            flash("Incorrect email or password for this account type.", "danger")
            return render_template("login.html", role=role)
        session.clear()
        session.update(user_id=user.id, name=user.name, role=user.role, company_id=user.company_id)
        return redirect(url_for("dashboard"))
    return render_template("login.html", role=role)

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required()
def dashboard():
    if session["role"] == "fresher":
        companies = Company.query.order_by(Company.name).all()
        applications = Application.query.filter_by(fresher_id=session["user_id"]).order_by(Application.created_at.desc()).all()
        return render_template("fresher_dashboard.html", companies=companies, applications=applications, learning_tips=LEARNING_TIPS)
    company = Company.query.get(session.get("company_id"))
    if not company:
        abort(403)
    domains = Domain.query.filter_by(company_id=company.id).order_by(Domain.name).all()
    selected_domain_id = request.args.get("domain_id", type=int)
    query = Application.query.filter_by(company_id=company.id)
    if selected_domain_id:
        query = query.filter_by(domain_id=selected_domain_id)
    applications = query.order_by(Application.score.desc(), Application.created_at.asc()).all()
    return render_template("hr_dashboard.html", company=company, domains=domains,
                           applications=applications, selected_domain_id=selected_domain_id)

@app.route("/apply", methods=["POST"])
@login_required("fresher")
def apply():
    company = Company.query.get_or_404(request.form.get("company_id", type=int))
    domain = Domain.query.get_or_404(request.form.get("domain_id", type=int))
    if domain.company_id != company.id:
        abort(400)
    file = request.files.get("resume")
    if not file or not file.filename:
        flash("Please choose a resume file.", "danger"); return redirect(url_for("dashboard"))
    original = secure_filename(file.filename)
    ext = Path(original).suffix.lower()
    if ext not in (".pdf", ".docx"):
        flash("Only PDF and DOCX resumes are supported.", "danger"); return redirect(url_for("dashboard"))
    safe_name = f"user{session['user_id']}_{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}{ext}"
    destination = UPLOAD_DIR / safe_name
    file.save(destination)
    try:
        text = extract_resume_text(destination)
    except Exception:
        destination.unlink(missing_ok=True)
        flash("We could not read that file. Please upload a valid PDF or DOCX.", "danger")
        return redirect(url_for("dashboard"))
    if len(text.strip()) < 40:
        destination.unlink(missing_ok=True)
        flash("No readable text was found. Please upload a text-based PDF or DOCX (not a scanned image).", "danger")
        return redirect(url_for("dashboard"))
    score, matched, missing = evaluate_resume(text, domain.name)
    existing = Application.query.filter_by(fresher_id=session["user_id"], company_id=company.id, domain_id=domain.id).first()
    if existing:
        old_path = UPLOAD_DIR / existing.resume_filename
        existing.resume_filename = safe_name
        existing.score = score
        existing.matched_skills = ", ".join(matched)
        existing.missing_skills = ", ".join(missing)
        existing.status = "Under Review"
        existing.created_at = datetime.utcnow()
        old_path.unlink(missing_ok=True)
    else:
        db.session.add(Application(fresher_id=session["user_id"], company_id=company.id, domain_id=domain.id,
                                   resume_filename=safe_name, score=score, matched_skills=", ".join(matched),
                                   missing_skills=", ".join(missing)))
    db.session.commit()
    flash(f"Resume evaluated! Your domain match score is {score}/100.", "success")
    return redirect(url_for("dashboard"))

@app.route("/resume/<int:application_id>")
@login_required()
def resume(application_id):
    application = Application.query.get_or_404(application_id)
    if session["role"] == "fresher" and application.fresher_id != session["user_id"]:
        abort(403)
    if session["role"] == "hr" and application.company_id != session.get("company_id"):
        abort(403)
    return send_from_directory(UPLOAD_DIR, application.resume_filename, as_attachment=False)

@app.route("/application/<int:application_id>/status", methods=["POST"])
@login_required("hr")
def update_status(application_id):
    application = Application.query.get_or_404(application_id)
    if application.company_id != session.get("company_id"):
        abort(403)
    status = request.form.get("status")
    if status not in ("Shortlisted", "Hired", "Rejected", "Under Review"):
        abort(400)
    application.status = status
    db.session.commit()
    flash(f"Candidate status updated to {status}.", "success")
    return redirect(url_for("dashboard", domain_id=request.form.get("domain_id", type=int)))

@app.errorhandler(413)
def too_large(_):
    flash("File is too large. Maximum upload size is 8 MB.", "danger")
    return redirect(url_for("dashboard"))

with app.app_context():
    db.create_all()
    seed_data()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=os.environ.get("FLASK_DEBUG") == "1")
