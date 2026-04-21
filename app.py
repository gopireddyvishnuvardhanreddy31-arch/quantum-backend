import sqlite3
import random
import base64
import os

from flask import Flask, request, jsonify, session
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# ---------------- SESSION ----------------
app.secret_key = "super_secret_quantum_key_123"

# ---------------- DB ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")

print("Using DB:", DB_PATH)

# ---------------- CORS ----------------
CORS(app,
     supports_credentials=True,
     origins=["https://quantum-secure-app-2026.netlify.app"])

# ---------------- INIT DB ----------------
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

# ---------------- QKD ----------------
def generate_bits(n=16):
    return [random.randint(0, 1) for _ in range(n)]

def generate_bases(n=16):
    return [random.choice(['+', 'x']) for _ in range(n)]

def xor_cipher(message, key):
    if not key:
        return ""

    key_str = ''.join(map(str, key))
    return ''.join(
        chr(ord(c) ^ ord(key_str[i % len(key_str)]))
        for i, c in enumerate(message)
    )

# ---------------- SIGNUP ----------------
@app.route('/signup', methods=['POST'])
def signup():
    data = request.get_json(force=True)   # 🔥 FIX

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "Empty input"}), 400

    username = username.strip().lower()
    password = password.strip()

    hashed = generate_password_hash(password)

    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (username, hashed)
        )
        conn.commit()
        conn.close()
        return jsonify({"message": "Signup successful"})
    except Exception as e:
        print("SIGNUP ERROR:", e)
        return jsonify({"error": "User exists"}), 400

# ---------------- LOGIN ----------------
@app.route('/login', methods=['POST'])
def login():
    data = request.get_json(force=True)   # 🔥 FIX

    username = data.get("username")
    password = data.get("password")

    print("RAW DATA:", data)

    if not username or not password:
        return jsonify({"error": "Empty input"}), 400

    username = username.strip().lower()
    password = password.strip()

    conn = sqlite3.connect(DB_PATH)
    user = conn.execute(
        "SELECT password FROM users WHERE username=?",
        (username,)
    ).fetchone()
    conn.close()

    print("USERNAME:", username)
    print("PASSWORD:", password)
    print("DB USER:", user)

    if user and check_password_hash(user[0], password):
        session["user"] = username
        return jsonify({"message": "Login successful"})

    return jsonify({"error": "Invalid credentials"}), 401

# ---------------- KEY ----------------
@app.route('/generate-key', methods=['POST'])
def generate_key():
    if "user" not in session:
        return jsonify({"error": "Login required"}), 401

    bits = generate_bits()
    b1 = generate_bases()
    b2 = generate_bases()

    key = [bits[i] for i in range(len(bits)) if b1[i] == b2[i]]
    session["key"] = key

    return jsonify({"message": "Key generated", "length": len(key)})

# ---------------- ENCRYPT ----------------
@app.route('/encrypt', methods=['POST'])
def encrypt():
    if "user" not in session:
        return jsonify({"error": "Login required"}), 401

    data = request.get_json(force=True)
    message = data.get("message", "")

    key = session.get("key", [])
    encrypted = xor_cipher(message, key)
    encoded = base64.b64encode(encrypted.encode()).decode()

    return jsonify({"encrypted": encoded})

# ---------------- DECRYPT ----------------
@app.route('/decrypt', methods=['POST'])
def decrypt():
    if "user" not in session:
        return jsonify({"error": "Login required"}), 401

    data = request.get_json(force=True)
    message = data.get("message", "")

    key = session.get("key", [])

    try:
        decoded = base64.b64decode(message).decode()
        decrypted = xor_cipher(decoded, key)
        return jsonify({"decrypted": decrypted})
    except:
        return jsonify({"error": "Failed"}), 400

# ---------------- USERS ----------------
@app.route('/users')
def users():
    conn = sqlite3.connect(DB_PATH)
    data = conn.execute("SELECT username FROM users").fetchall()
    conn.close()
    return jsonify(data)
@app.route('/')
def home():
    return jsonify({"status": "Backend running successfully"})

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
