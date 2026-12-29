import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

conn = sqlite3.connect("database.db")

conn.execute("""
    CREATE TABLE IF NOT EXISTS admins (
        admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
""")

password = generate_password_hash("Admin@123")

conn.execute("""
    INSERT INTO admins (name, email, password)
    VALUES (?, ?, ?)
    ON CONFLICT(email)
    DO UPDATE SET password = excluded.password
""", (
    "Administrator",
    "admin@example.com",
    password
))

conn.commit()

print("Admin account created successfully!")

admin = conn.execute("""
    SELECT admin_id, name, email, password
    FROM admins
    WHERE email = ?
""", ("admin@example.com",)).fetchone()

print("Admin details:", admin[:3])

# Verify password before closing database
result = check_password_hash(admin[3], "Admin@123")

print("Password verification:", result)

conn.close()