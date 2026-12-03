# HelpHub – Smart Community Support

HelpHub is a mobile-first community support web app built with Python Flask, SQLite, HTML and CSS. People can post requests for help, browse open requests, and register as volunteers.

## Features
- User registration and login (passwords are hashed)
- Create community help requests: food, healthcare, blood donation, education, and other
- Dashboard showing relevant requests
- Volunteer profile with skills and availability
- Admin dashboard access to update request status
- Responsive layout for mobile and desktop

## Requirements
- Python 3.9+
- VS Code (recommended)

## Run locally (Windows)
1. Extract the ZIP and open the `HelpHub` folder in VS Code.
2. Open **Terminal → New Terminal**.
3. Create a virtual environment:
   ```powershell
   py -m venv .venv
   ```
4. Activate it:
   ```powershell
   .venv\Scripts\activate
   ```
5. Install dependencies:
   ```powershell
   py -m pip install -r requirements.txt
   ```
6. Start the app:
   ```powershell
   py app.py
   ```
7. Open `http://127.0.0.1:5000` in your browser.

The SQLite database is created automatically on first run.

## Demo admin account
- Email: `admin@helphub.local`
- Password: `Admin@123`

Change the demo admin password and `SECRET_KEY` before deploying publicly. This starter project is for learning; add CSRF protection, rate limiting, email verification and production server configuration before real-world use.

## Push to GitHub
Create a **new empty repository** on GitHub (do not add a README or .gitignore there). Then run these commands in the VS Code terminal from inside the `HelpHub` folder:

```bash
git init
git add .
git commit -m "Add HelpHub community support web app"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/HelpHub.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username. Do not upload your `.venv`, database file, passwords, or secret keys.

## Project structure
```text
HelpHub/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── request_help.html
│   └── volunteer.html
└── static/
    └── style.css
```
