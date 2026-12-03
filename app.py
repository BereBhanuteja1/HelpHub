from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3, os
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
DB_PATH = os.path.join(os.path.dirname(__file__), "helphub.db")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL, password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user')""")
        con.execute("""CREATE TABLE IF NOT EXISTS requests(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            category TEXT NOT NULL, title TEXT NOT NULL, description TEXT NOT NULL,
            location TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Open',
            created_at TEXT NOT NULL, FOREIGN KEY(user_id) REFERENCES users(id))""")
        con.execute("""CREATE TABLE IF NOT EXISTS volunteers(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            skill TEXT NOT NULL, availability TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id), UNIQUE(user_id))""")
        # Demo admin: admin@helphub.local / Admin@123
        exists = con.execute("SELECT id FROM users WHERE email=?", ("admin@helphub.local",)).fetchone()
        if not exists:
            con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                        ("HelpHub Admin", "admin@helphub.local",
                         generate_password_hash("Admin@123"), "admin"))

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.context_processor
def inject_user():
    return {"current_user": session.get("name"), "role": session.get("role")}

@app.route("/")
def index():
    with db() as con:
        total = con.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
        open_count = con.execute("SELECT COUNT(*) FROM requests WHERE status='Open'").fetchone()[0]
        volunteers = con.execute("SELECT COUNT(*) FROM volunteers").fetchone()[0]
        recent = con.execute("""SELECT requests.*, users.name AS author FROM requests
            JOIN users ON users.id=requests.user_id ORDER BY requests.id DESC LIMIT 5""").fetchall()
    return render_template("index.html", total=total, open_count=open_count,
                           volunteers=volunteers, recent=recent)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 6:
            flash("Enter all details. Password must be at least 6 characters.", "danger")
        else:
            try:
                with db() as con:
                    con.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                                (name, email, generate_password_hash(password)))
                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("That email is already registered.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    with db() as con:
        if session.get("role") == "admin":
            rows = con.execute("""SELECT requests.*, users.name AS author FROM requests
                JOIN users ON users.id=requests.user_id ORDER BY requests.id DESC""").fetchall()
        else:
            rows = con.execute("""SELECT requests.*, users.name AS author FROM requests
                JOIN users ON users.id=requests.user_id
                WHERE requests.user_id=? OR requests.status='Open'
                ORDER BY requests.id DESC""", (session["user_id"],)).fetchall()
        volunteer = con.execute("SELECT * FROM volunteers WHERE user_id=?", (session["user_id"],)).fetchone()
    return render_template("dashboard.html", requests=rows, volunteer=volunteer)

@app.route("/request-help", methods=["GET", "POST"])
@login_required
def request_help():
    if request.method == "POST":
        category = request.form.get("category", "")
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        location = request.form.get("location", "").strip()
        if not all([category, title, description, location]):
            flash("Please complete every field.", "danger")
        else:
            with db() as con:
                con.execute("""INSERT INTO requests(user_id,category,title,description,location,created_at)
                    VALUES(?,?,?,?,?,?)""",
                    (session["user_id"], category, title, description, location,
                     datetime.now().strftime("%d %b %Y, %I:%M %p")))
            flash("Your help request has been posted.", "success")
            return redirect(url_for("dashboard"))
    return render_template("request_help.html")

@app.route("/volunteer", methods=["GET", "POST"])
@login_required
def volunteer():
    if request.method == "POST":
        skill = request.form.get("skill", "").strip()
        availability = request.form.get("availability", "").strip()
        if skill and availability:
            with db() as con:
                con.execute("""INSERT INTO volunteers(user_id,skill,availability) VALUES(?,?,?)
                    ON CONFLICT(user_id) DO UPDATE SET skill=excluded.skill, availability=excluded.availability""",
                    (session["user_id"], skill, availability))
            flash("Your volunteer profile has been saved.", "success")
            return redirect(url_for("dashboard"))
        flash("Please enter your skill and availability.", "danger")
    with db() as con:
        volunteer_data = con.execute("SELECT * FROM volunteers WHERE user_id=?", (session["user_id"],)).fetchone()
    return render_template("volunteer.html", volunteer=volunteer_data)

@app.route("/admin/status/<int:request_id>", methods=["POST"])
@login_required
def update_status(request_id):
    if session.get("role") != "admin":
        flash("Admin access required.", "danger")
        return redirect(url_for("dashboard"))
    status = request.form.get("status")
    if status in ("Open", "In Progress", "Resolved"):
        with db() as con:
            con.execute("UPDATE requests SET status=? WHERE id=?", (status, request_id))
        flash("Request status updated.", "success")
    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
