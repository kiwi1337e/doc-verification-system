import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

DB_NAME = "documents.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin', 'verifier')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        is_active INTEGER DEFAULT 1
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        hash TEXT NOT NULL,
        student_name TEXT,
        roll_number TEXT,
        course TEXT,
        issue_date TEXT,
        institute TEXT,
        uploaded_by TEXT,
        uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS verification_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        result TEXT NOT NULL,
        verified_by TEXT,
        verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    conn.commit()
    conn.close()

def register_user(username, password, role):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        hashed = generate_password_hash(password)
        c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                  (username, hashed, role))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False

def get_user(username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND is_active=1", (username,))
    user = c.fetchone()
    conn.close()
    return user

def get_all_verifiers():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, username, created_at, is_active FROM users WHERE role='verifier'")
    result = c.fetchall()
    conn.close()
    return result

def toggle_verifier(user_id, status):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE users SET is_active=? WHERE id=?", (status, user_id))
    conn.commit()
    conn.close()

def save_document(filename, hash_value, metadata, uploaded_by):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''INSERT INTO documents
        (filename, hash, student_name, roll_number, course, issue_date, institute, uploaded_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
        (filename, hash_value,
         metadata.get('student_name'), metadata.get('roll_number'),
         metadata.get('course'),       metadata.get('issue_date'),
         metadata.get('institute'),    uploaded_by))
    conn.commit()
    conn.close()

def get_document(filename):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM documents WHERE filename=? ORDER BY id DESC LIMIT 1", (filename,))
    result = c.fetchone()
    conn.close()
    return result

def get_all_documents():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM documents ORDER BY uploaded_at DESC")
    result = c.fetchall()
    conn.close()
    return result

def save_log(filename, result, verified_by):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO verification_logs (filename, result, verified_by) VALUES (?, ?, ?)",
              (filename, result, verified_by))
    conn.commit()
    conn.close()

def get_all_logs():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM verification_logs ORDER BY verified_at DESC LIMIT 50")
    result = c.fetchall()
    conn.close()
    return result

def get_stats():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM documents")
    total_docs = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM verification_logs")
    total_verifications = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM verification_logs WHERE result='TAMPERED'")
    total_tampered = c.fetchone()[0]
    conn.close()
    return {
        "total_docs": total_docs,
        "total_verifications": total_verifications,
        "total_tampered": total_tampered
    }