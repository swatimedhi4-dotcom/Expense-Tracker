import sqlite3
from datetime import date
from pathlib import Path

from flask import g
from werkzeug.security import generate_password_hash


DATABASE_PATH = Path(__file__).resolve().parent.parent / "expense_tracker.db"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            date TEXT NOT NULL,
            description TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """
    )


def seed_db():
    db = get_db()
    existing_user = db.execute("SELECT id FROM users LIMIT 1").fetchone()
    if existing_user is not None:
        return

    password_hash = generate_password_hash("demo123")
    cursor = db.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Demo User", "demo@spendly.com", password_hash),
    )
    user_id = cursor.lastrowid

    today = date.today()
    year_month = today.strftime("%Y-%m")
    days = (1, 3, 5, 8, 10, 12, 15, 18)
    expenses = [
        (8.50, "Food", "Groceries"),
        (240.00, "Bills", "Electricity bill"),
        (55.00, "Transport", "Monthly bus pass"),
        (600.00, "Shopping", "Clothing"),
        (350.00, "Entertainment", "Movie and snacks"),
        (120.00, "Health", "Pharmacy"),
        (65.00, "Food", "Dinner"),
        (300.00, "Other", "Miscellaneous"),
    ]

    db.executemany(
        """
        INSERT INTO expenses (user_id, amount, category, date, description)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (user_id, amount, category, f"{year_month}-{day:02d}", description)
            for day, (amount, category, description) in zip(days, expenses)
        ],
    )
    db.commit()
