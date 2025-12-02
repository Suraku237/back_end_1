import sqlite3
import hashlib
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import date

app = Flask(__name__)
CORS(app)


# ------------------- Utilities -------------------
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def get_db():
    conn = sqlite3.connect("users.db")
    conn.row_factory = sqlite3.Row
    return conn


# ------------------- Database Setup -------------------
with get_db() as conn:
    conn.execute("""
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
    conn.commit()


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
    if len(password) < 9:
        return jsonify({"success": False, "message": "Password must be at least 9 characters."})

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
                "balance": row["balance"],
                "managed_total": row["managed_total"],
                "daily_amount": row["daily_amount"],
                "days": row["days"],
                "withdrawn_today": row["withdrawn_today"],
                "last_withdraw_date": row["last_withdraw_date"]
            })
        return jsonify({"success": False, "message": "Invalid username or password."})
    except Exception as e:
        return jsonify({"success": False, "message": f"Server error: {e}"})


# ------------------- Deposit -------------------
@app.route("/deposit", methods=["POST"])
def deposit():
    data = request.json
    try:
        username = str(data.get("username")).strip()
        amount = float(data.get("amount"))
    except Exception:
        return jsonify({"success": False, "message": "Invalid input types."})

    if amount <= 0:
        return jsonify({"success": False, "message": "Deposit amount must be positive."})

    try:
        with get_db() as conn:
            row = conn.execute("SELECT balance FROM users WHERE username=?", (username,)).fetchone()
            if not row:
                return jsonify({"success": False, "message": "User not found."})

            new_balance = row["balance"] + amount
            conn.execute("UPDATE users SET balance=? WHERE username=?", (new_balance, username))
            conn.commit()

        return jsonify({"success": True, "message": "Deposit successful!", "new_balance": new_balance})
    except Exception as e:
        return jsonify({"success": False, "message": f"Server error: {e}"})


# ------------------- Manage -------------------
@app.route("/manage", methods=["POST"])
def manage():
    data = request.json
    try:
        username = str(data.get("username")).strip()
        amount = float(data.get("amount"))
        days = int(data.get("days"))
    except Exception:
        return jsonify({"success": False, "message": "Invalid input types."})

    if amount <= 0 or days <= 0:
        return jsonify({"success": False, "message": "Amount and days must be greater than 0."})

    try:
        with get_db() as conn:
            row = conn.execute("SELECT balance FROM users WHERE username=?", (username,)).fetchone()
            if not row:
                return jsonify({"success": False, "message": "User not found."})
            if amount > row["balance"]:
                return jsonify({"success": False, "message": "Insufficient balance."})

            daily_amount = amount / days
            conn.execute("""
                UPDATE users
                SET managed_total=?, daily_amount=?, days=?, withdrawn_today=0, last_withdraw_date=NULL
                WHERE username=?
            """, (amount, daily_amount, days, username))
            conn.commit()

        return jsonify({"success": True, "message": f"Managed {amount} over {days} days.", "daily_amount": daily_amount})
    except Exception as e:
        return jsonify({"success": False, "message": f"Server error: {e}"})


# ------------------- Withdraw -------------------
@app.route("/withdraw", methods=["POST"])
def withdraw():
    data = request.json
    try:
        username = str(data.get("username")).strip()
        amount = float(data.get("amount"))
    except Exception:
        return jsonify({"success": False, "message": "Invalid input types."})

    if amount <= 0:
        return jsonify({"success": False, "message": "Withdrawal amount must be positive."})

    today = date.today().isoformat()

    try:
        with get_db() as conn:
            row = conn.execute("""
                SELECT balance, managed_total, daily_amount, withdrawn_today, last_withdraw_date
                FROM users WHERE username=?
            """, (username,)).fetchone()
            if not row:
                return jsonify({"success": False, "message": "User not found."})

            withdrawn_today = row["withdrawn_today"] or 0
            if row["last_withdraw_date"] != today:
                withdrawn_today = 0

            remaining_today = row["daily_amount"] - withdrawn_today
            if amount > remaining_today:
                return jsonify({"success": False,
                                "message": f"You can withdraw up to {remaining_today:.2f} today."})
            if amount > row["managed_total"]:
                return jsonify({"success": False, "message": "Cannot withdraw more than managed total."})

            new_balance = row["balance"] - amount
            new_managed_total = row["managed_total"] - amount
            new_withdrawn_today = withdrawn_today + amount

            conn.execute("""
                UPDATE users
                SET balance=?, managed_total=?, withdrawn_today=?, last_withdraw_date=?
                WHERE username=?
            """, (new_balance, new_managed_total, new_withdrawn_today, today, username))
            conn.commit()

        return jsonify({
            "success": True,
            "message": f"Withdrew {amount} successfully.",
            "new_balance": new_balance,
            "remaining_managed": new_managed_total,
            "remaining_today": row["daily_amount"] - new_withdrawn_today
        })
    except Exception as e:
        return jsonify({"success": False, "message": f"Server error: {e}"})


# ------------------- Run Server -------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
