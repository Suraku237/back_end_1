import sqlite3
import hashlib
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def get_db():
    conn = sqlite3.connect("users.db")
    conn.row_factory = sqlite3.Row
    return conn

# ------------------- Database Setup with Column Updates -------------------
def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Create table with all columns
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            age INTEGER NOT NULL,
            balance REAL DEFAULT 0,
            managed_total REAL DEFAULT 0,
            daily_amount REAL DEFAULT 0,
            days INTEGER DEFAULT 0,
            withdrawn_today REAL DEFAULT 0,
            last_withdraw_date TEXT
        )
    """)
    
    # Check if balance column exists, if not add it
    cursor.execute("PRAGMA table_info(users)")
    columns = [column[1] for column in cursor.fetchall()]
    
    # Add missing columns if they don't exist
    if 'balance' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN balance REAL DEFAULT 0")
    if 'managed_total' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN managed_total REAL DEFAULT 0")
    if 'daily_amount' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN daily_amount REAL DEFAULT 0")
    if 'days' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN days INTEGER DEFAULT 0")
    if 'withdrawn_today' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN withdrawn_today REAL DEFAULT 0")
    if 'last_withdraw_date' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN last_withdraw_date TEXT")
    
    conn.commit()
    conn.close()

# Initialize database on startup
init_db()

# ------------------- Registration -------------------
@app.route("/register", methods=["POST"])
def register():
    data = request.json
    try:
        username = str(data.get("username")).strip()
        password = str(data.get("password"))
        confirm_password = str(data.get("confirm_password"))
        age = int(data.get("age"))
    except Exception:
        return jsonify({"success": False, "message": "Invalid input types."})

    if password != confirm_password:
        return jsonify({"success": False, "message": "Passwords do not match."})
    if len(password) < 6:  # Changed from 9 to 6 to match frontend validation
        return jsonify({"success": False, "message": "Password must be at least 6 characters."})

    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO users (username, password, age, balance) VALUES (?, ?, ?, ?)",
                (username, hash_password(password), age, 0)
            )
            conn.commit()
        return jsonify({"success": True, "message": "Registration successful!"})
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "message": "Username already exists."})
    except Exception as e:
        return jsonify({"success": False, "message": f"Server error: {e}"})

# ------------------- Login -------------------
@app.route("/login", methods=["POST"])
def login():
    data = request.json
    username = str(data.get("username")).strip()
    password = str(data.get("password"))

    try:
        with get_db() as conn:
            row = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()

        if row and row["password"] == hash_password(password):
            return jsonify({
                "success": True,
                "message": "Login successful!",
                "username": username,
                "age": row["age"],
                "balance": row["balance"] or 0,
                "managed_total": row["managed_total"] or 0,
                "daily_amount": row["daily_amount"] or 0,
                "days": row["days"] or 0,
                "withdrawn_today": row["withdrawn_today"] or 0,
                "last_withdraw_date": row["last_withdraw_date"]
            })
        return jsonify({"success": False, "message": "Invalid username or password."})
    except Exception as e:
        return jsonify({"success": False, "message": f"Server error: {e}"})

# ------------------- Debug Endpoint -------------------
@app.route("/debug", methods=["GET"])
def debug():
    """Debug endpoint to check database structure"""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(users)")
            columns = cursor.fetchall()
            cursor.execute("SELECT * FROM users")
            users = cursor.fetchall()
            
        return jsonify({
            "success": True,
            "columns": [{"name": col[1], "type": col[2]} for col in columns],
            "users_count": len(users),
            "users": [dict(user) for user in users]
        })
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

# ------------------- Run Server -------------------
if __name__ == "__main__":
    print("Starting server...")
    print("Database initialized")
    print("Server running on http://0.0.0.0:5000")
    print("Debug endpoint: http://localhost:5000/debug")
    app.run(host="0.0.0.0", port=5000, debug=True)