from flask import Flask, request, render_template, redirect, url_for, flash, session
from functools import wraps
import os
from hasher import generate_hash
from database import (init_db, get_user, register_user, get_all_verifiers,
                      toggle_verifier, save_document, get_document,
                      get_all_documents, save_log, get_all_logs, get_stats)
from verify import verify_document
from werkzeug.security import check_password_hash

app = Flask(__name__)
app.secret_key = "cybersec_secret_2026"
UPLOAD_FOLDER = "uploads"

init_db()

# ── Decorators ─────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin access only.", "error")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated

# ── Signup ─────────────────────────────────────────────
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()
        role     = request.form["role"]

        if not username or not password:
            flash("Username and password are required.", "error")
            return redirect(url_for("signup"))

        if register_user(username, password, role):
            flash("Account created! Please log in.", "success")
            return redirect(url_for("login"))
        else:
            flash("Username already taken. Try another.", "error")
    return render_template("signup.html")

# ── Login ──────────────────────────────────────────────
@app.route("/", methods=["GET", "POST"])
def login():
    if "user" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()
        user     = get_user(username)
        if user and check_password_hash(user[2], password):
            session["user"] = user[1]
            session["role"] = user[3]
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ── Dashboard ──────────────────────────────────────────
@app.route("/dashboard")
@login_required
def dashboard():
    stats = get_stats()
    logs  = get_all_logs()
    if session["role"] == "admin":
        docs      = get_all_documents()
        verifiers = get_all_verifiers()
        return render_template("admin_dashboard.html",
                               stats=stats, logs=logs,
                               docs=docs, verifiers=verifiers)
    else:
        return render_template("verifier_dashboard.html",
                               stats=stats, logs=logs)

# ── Admin: register document ───────────────────────────
@app.route("/register", methods=["POST"])
@login_required
@admin_required
def register():
    file = request.files.get("document")
    if not file or file.filename == "":
        flash("No file selected.", "error")
        return redirect(url_for("dashboard"))

    file_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(file_path)
    hash_value = generate_hash(file_path)

    metadata = {
        "student_name": request.form.get("student_name", ""),
        "roll_number":  request.form.get("roll_number", ""),
        "course":       request.form.get("course", ""),
        "issue_date":   request.form.get("issue_date", ""),
        "institute":    request.form.get("institute", ""),
    }
    save_document(file.filename, hash_value, metadata, session["user"])
    flash(f"'{file.filename}' registered successfully!", "success")
    return redirect(url_for("dashboard"))

# ── Verifier: verify document ──────────────────────────
@app.route("/verify", methods=["POST"])
@login_required
def verify():
    file = request.files.get("document")
    if not file or file.filename == "":
        flash("No file selected.", "error")
        return redirect(url_for("dashboard"))

    temp_path = os.path.join(UPLOAD_FOLDER, "temp_" + file.filename)
    file.save(temp_path)
    status, message, doc = verify_document(temp_path, file.filename)
    os.remove(temp_path)

    save_log(file.filename, status, session["user"])
    return render_template("result.html", result=status, message=message, doc=doc)

# ── Admin: manage verifiers ────────────────────────────
@app.route("/toggle_verifier/<int:user_id>/<int:status>")
@login_required
@admin_required
def toggle_verifier_route(user_id, status):
    toggle_verifier(user_id, status)
    flash("Verifier status updated.", "success")
    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    app.run(debug=True)