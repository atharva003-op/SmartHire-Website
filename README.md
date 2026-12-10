# SmartHire

A responsive AI-assisted recruitment demo for freshers and HR teams. It includes separate role-based authentication, seven seeded companies, company-specific domains, PDF/DOCX resume uploads, domain skill matching, candidate ranking and hiring status updates. The fresher dashboard also shows detected skills, missing skills, practical learning suggestions and a re-upload action. An About page explains the platform and how its score works.

## Requirements

- Python 3.10 or newer (Python 3.12 recommended)
- VS Code
- Internet connection for the first package installation

## Run locally in VS Code (Windows PowerShell)

1. Extract `SmartHire.zip`.
2. Open the extracted `SmartHire` folder in VS Code.
3. Open **Terminal → New Terminal**.
4. Run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python app.py
```

If Python 3.12 is not installed, use `py -m venv .venv` instead of the first command. If PowerShell blocks activation, run this once in that terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Then open **http://127.0.0.1:5000** in Chrome.

## Quick test

1. Click **Explore opportunities** and create a Fresher account.
2. Open a company card, expand its domains, choose a domain and upload a text-based PDF or DOCX resume.
3. Your match score, matched skills and skills to develop are saved.
4. Log out and create an HR account. Select the same company.
5. The HR dashboard lists candidates for that company, ordered by score. Filter by domain, open a resume, and update the candidate status to Shortlisted, Hired or Rejected.

You can create more than one HR account for the same company. HR accounts are associated with the company selected during signup.

## Important about resume scoring

The included evaluator extracts text from PDF/DOCX and calculates a transparent domain keyword match score (0–100), with small bonuses for project and education signals. It does not call an external LLM and does not claim to understand a resume like a human recruiter. Scores are decision-support only; HR should review resumes and candidates fairly. Scanned/image-only PDFs may not contain extractable text and are rejected with a helpful message.

## Database

Local development uses SQLite automatically. It creates `smarthire.db` and seeds the seven sample companies/domains on first run.

For hosted MySQL, set `DATABASE_URL` to a MySQL connection string, for example:

```text
mysql+pymysql://USERNAME:PASSWORD@HOST:PORT/DATABASE
```

For Aiven, enable SSL according to your Aiven connection settings. If your service requires a CA certificate, place the CA file securely on the host and use the provider's supported SSL connection parameters. Do not commit passwords or certificates to GitHub.

## Deployment on Render (single web service)

1. Push the extracted project to a new GitHub repository.
2. In Render, create **New → Web Service** and connect the repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add environment variables:
   - `SECRET_KEY`: a long random secret
   - `DATABASE_URL`: your MySQL connection URL (optional only for a temporary demo; SQLite on ephemeral hosting is not persistent)
   - `UPLOAD_FOLDER`: `/var/data/uploads` if using a Render persistent disk
6. If using persistent uploads, attach a Render disk mounted at `/var/data` and set `UPLOAD_FOLDER=/var/data/uploads`.
7. Deploy and test `https://YOUR-SERVICE.onrender.com/health`.

**Important:** Render's ordinary filesystem is ephemeral. For persistent resume storage, attach a persistent disk or configure an object-storage service before real use. The app stores uploads locally by default; a production disk or object storage is necessary to retain them across redeploys. Free Render services may not support persistent disks on all plans.

## Security / production checklist

- Change `SECRET_KEY` to a strong random value.
- Use HTTPS and a managed MySQL database.
- Keep `.env`, database passwords and API keys out of GitHub.
- Configure persistent file storage and backups.
- Add email verification, password reset, CSRF protection, rate limiting, malware scanning and audit logs before public production use.
- The included demo has role separation and company-scoped HR access, but is a starter project rather than a certified production hiring system.

## Project structure

```text
SmartHire/
├── app.py
├── requirements.txt
├── Procfile
├── render.yaml
├── .env.example
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── signup.html
│   ├── fresher_dashboard.html
│   └── hr_dashboard.html
├── static/
│   ├── css/style.css
│   └── js/main.js
└── uploads/
```
