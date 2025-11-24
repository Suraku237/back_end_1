import sqlite3
import hashlib

# Connect to SQLite database (creates users.db if it doesn't exist)
conn = sqlite3.connect("users.db")
c = conn.cursor()

# Create table if it doesn't exist
c.execute("""
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password TEXT,
    age INTEGER
)
""")
conn.commit()

# Helper function to hash passwords
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Register a new user
def register():
    username = input("Enter a username: ").strip()
    password = input("Enter a password: ").strip()
    confirm_password = input("Confirm password: ").strip()
    age = input("Enter your age: ").strip()

    if password != confirm_password:
        print("Passwords do not match. Try again.")
        return

    if len(password) < 9:
        print("Your password is not strong enough. Must be at least 9 characters.")
        return

    # Attempt to insert new user into database
    try:
        c.execute("INSERT INTO users (username, password, age) VALUES (?, ?, ?)",
                  (username, hash_password(password), age))
        conn.commit()
        print("Registration successful!")
    except sqlite3.IntegrityError:
        print("Username already exists. Try another one.")

# Login existing user
def login():
    username = input("Enter your username: ").strip()
    password = input("Enter your password: ").strip()

    c.execute("SELECT password, age FROM users WHERE username=?", (username,))
    row = c.fetchone()
    if row and row[0] == hash_password(password):
        print(f"Welcome back, {username}! Age: {row[1]}")
    else:
        print("Invalid username or password.")

# Main program loop
def main():
    while True:
        print("\n1. Register")
        print("2. Login")
        print("3. Exit")
        choice = input("Choose an option: ")

        if choice == "1":
            register()
        elif choice == "2":
            login()
        elif choice == "3":
            print("Goodbye!")
            break
        else:
            print("Invalid option. Try again.")

if __name__ == "__main__":
    main()
