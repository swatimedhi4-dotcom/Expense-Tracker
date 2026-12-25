import re
import sqlite3
import os
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from database.db import close_db, get_db, init_db, seed_db
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = "spendly-development-secret"
app.teardown_appcontext(close_db)

EXPENSE_CATEGORIES = [
    "Food",
    "Transport",
    "Bills",
    "Health",
    "Entertainment",
    "Shopping",
    "Other",
]


with app.app_context():
    init_db()
    seed_db()


def get_expense_summary(db, user_id):
    current_month = date.today().strftime("%Y-%m")
    monthly_total = db.execute(
        "SELECT COALESCE(SUM(amount), 0) "
        "FROM expenses "
        "WHERE user_id = ? AND substr(date, 1, 7) = ?",
        (user_id, current_month),
    ).fetchone()[0]

    totals = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count "
        "FROM expenses WHERE user_id = ?",
        (user_id,),
    ).fetchone()

    return {
        "monthly_total": monthly_total,
        "total_spent": totals["total"],
        "expense_count": totals["count"],
    }


def get_authenticated_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None

    user = get_db().execute(
        "SELECT id, name, email, created_at "
        "FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if user is None:
        session.clear()
        return None

    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    return user


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if get_authenticated_user() is not None:
        return redirect(url_for("profile"))

    if request.method == "GET":
        return render_template("register.html", name="", email="", error=None)

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not name:
        return render_template(
            "register.html",
            name=name,
            email=email,
            error="Please enter your full name.",
        )

    if not email or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return render_template(
            "register.html",
            name=name,
            email=email,
            error="Please enter a valid email address.",
        )

    if len(password) < 8:
        return render_template(
            "register.html",
            name=name,
            email=email,
            error="Password must be at least 8 characters.",
        )

    db = get_db()
    existing_user = db.execute(
        "SELECT id FROM users WHERE lower(email) = ?",
        (email,),
    ).fetchone()

    if existing_user is not None:
        return render_template(
            "register.html",
            name=name,
            email=email,
            error="An account with this email already exists.",
        )

    try:
        db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, generate_password_hash(password)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return render_template(
            "register.html",
            name=name,
            email=email,
            error="An account with this email already exists.",
        )

    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if get_authenticated_user() is not None:
        return redirect(url_for("profile"))

    if request.method == "GET":
        return render_template("login.html", email="", error=None)

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    user = get_db().execute(
        "SELECT id, name, email, password_hash "
        "FROM users WHERE lower(email) = ?",
        (email,),
    ).fetchone()

    if user is None or not check_password_hash(user["password_hash"], password):
        return render_template(
            "login.html",
            email=email,
            error="Invalid email or password.",
        )

    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    return redirect(url_for("profile"))


@app.route("/terms")
def terms():
    return render_template("terms.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/profile")
def profile():
    user = get_authenticated_user()
    if user is None:
        return redirect(url_for("login"))

    user_id = user["id"]
    db = get_db()
    summary = get_expense_summary(db, user_id)

    from_date = request.args.get("from_date", "").strip()
    to_date = request.args.get("to_date", "").strip()
    filter_error = None

    parsed_from = None
    parsed_to = None

    if from_date:
        try:
            parsed_from = datetime.strptime(from_date, "%Y-%m-%d")
            if parsed_from.strftime("%Y-%m-%d") != from_date:
                raise ValueError
        except ValueError:
            filter_error = "Please enter valid dates in YYYY-MM-DD format."

    if to_date and filter_error is None:
        try:
            parsed_to = datetime.strptime(to_date, "%Y-%m-%d")
            if parsed_to.strftime("%Y-%m-%d") != to_date:
                raise ValueError
        except ValueError:
            filter_error = "Please enter valid dates in YYYY-MM-DD format."

    if (
        filter_error is None
        and parsed_from is not None
        and parsed_to is not None
        and parsed_from > parsed_to
    ):
        filter_error = "The from date cannot be later than the to date."

    if filter_error is not None:
        recent_expenses = db.execute(
            "SELECT id, date, category, description, amount "
            "FROM expenses "
            "WHERE user_id = ? "
            "ORDER BY date DESC, id DESC "
            "LIMIT 5",
            (user_id,),
        ).fetchall()
    elif parsed_from is not None and parsed_to is not None:
        recent_expenses = db.execute(
            "SELECT id, date, category, description, amount "
            "FROM expenses "
            "WHERE user_id = ? AND date >= ? AND date <= ? "
            "ORDER BY date DESC, id DESC "
            "LIMIT 5",
            (user_id, from_date, to_date),
        ).fetchall()
    elif parsed_from is not None:
        recent_expenses = db.execute(
            "SELECT id, date, category, description, amount "
            "FROM expenses "
            "WHERE user_id = ? AND date >= ? "
            "ORDER BY date DESC, id DESC "
            "LIMIT 5",
            (user_id, from_date),
        ).fetchall()
    elif parsed_to is not None:
        recent_expenses = db.execute(
            "SELECT id, date, category, description, amount "
            "FROM expenses "
            "WHERE user_id = ? AND date <= ? "
            "ORDER BY date DESC, id DESC "
            "LIMIT 5",
            (user_id, to_date),
        ).fetchall()
    else:
        recent_expenses = db.execute(
            "SELECT id, date, category, description, amount "
            "FROM expenses "
            "WHERE user_id = ? "
            "ORDER BY date DESC, id DESC "
            "LIMIT 5",
            (user_id,),
        ).fetchall()

    return render_template(
        "profile.html",
        user=user,
        monthly_total=summary["monthly_total"],
        total_spent=summary["total_spent"],
        expense_count=summary["expense_count"],
        recent_expenses=recent_expenses,
        from_date=from_date,
        to_date=to_date,
        filter_error=filter_error,
    )


@app.route("/api/summary")
def expense_summary():
    user_id = session.get("user_id")
    if user_id is None:
        return redirect(url_for("login"))

    db = get_db()
    user = db.execute(
        "SELECT id FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if user is None:
        session.clear()
        return redirect(url_for("login"))

    return jsonify(get_expense_summary(db, user_id))


@app.route("/expenses")
def expenses():
    user_id = session.get("user_id")
    if user_id is None:
        return redirect(url_for("login"))

    db = get_db()
    user = db.execute(
        "SELECT id, name, email, created_at "
        "FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if user is None:
        session.clear()
        return redirect(url_for("login"))

    summary = get_expense_summary(db, user_id)
    transaction_history = db.execute(
        "SELECT id, date, category, description, amount "
        "FROM expenses "
        "WHERE user_id = ? "
        "ORDER BY date DESC, id DESC",
        (user_id,),
    ).fetchall()

    return render_template(
        "profile.html",
        user=user,
        monthly_total=summary["monthly_total"],
        total_spent=summary["total_spent"],
        expense_count=summary["expense_count"],
        recent_expenses=transaction_history,
        expenses=transaction_history,
        transaction_history=transaction_history,
    )


@app.route("/expenses/category-breakdown")
def category_breakdown():
    user_id = session.get("user_id")
    if user_id is None:
        return redirect(url_for("login"))

    db = get_db()
    user = db.execute(
        "SELECT id FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if user is None:
        session.clear()
        return redirect(url_for("login"))

    breakdown = db.execute(
        "SELECT category, COALESCE(SUM(amount), 0) AS total "
        "FROM expenses "
        "WHERE user_id = ? "
        "GROUP BY category "
        "ORDER BY total DESC, category ASC",
        (user_id,),
    ).fetchall()

    return jsonify(
        category_breakdown=[
            {"category": row["category"], "total": row["total"]}
            for row in breakdown
        ]
    )


@app.route("/expenses/add", methods=["GET", "POST"])
def add_expense():
    user_id = session.get("user_id")
    if user_id is None:
        return redirect(url_for("login"))

    db = get_db()
    user = db.execute(
        "SELECT id FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if user is None:
        session.clear()
        return redirect(url_for("login"))

    if request.method == "GET":
        return render_template(
            "add_expense.html",
            categories=EXPENSE_CATEGORIES,
            error=None,
        )

    amount_value = request.form.get("amount", "").strip()
    category = request.form.get("category", "").strip()
    date_value = request.form.get("date", "").strip()
    description = request.form.get("description", "").strip()

    try:
        amount = Decimal(amount_value)
    except (InvalidOperation, ValueError):
        amount = None

    if amount is None or not amount.is_finite() or amount <= 0:
        return render_template(
            "add_expense.html",
            categories=EXPENSE_CATEGORIES,
            amount=amount_value,
            category_value=category,
            date_value=date_value,
            description=description,
            error="Please enter an amount greater than zero.",
        )

    if category not in EXPENSE_CATEGORIES:
        return render_template(
            "add_expense.html",
            categories=EXPENSE_CATEGORIES,
            amount=amount_value,
            category_value=category,
            date_value=date_value,
            description=description,
            error="Please select a valid category.",
        )

    if not date_value:
        return render_template(
            "add_expense.html",
            categories=EXPENSE_CATEGORIES,
            amount=amount_value,
            category_value=category,
            date_value=date_value,
            description=description,
            error="Please enter a valid date in YYYY-MM-DD format.",
        )

    try:
        parsed_date = datetime.strptime(date_value, "%Y-%m-%d")
        if parsed_date.strftime("%Y-%m-%d") != date_value:
            raise ValueError
    except ValueError:
        return render_template(
            "add_expense.html",
            categories=EXPENSE_CATEGORIES,
            amount=amount_value,
            category_value=category,
            date_value=date_value,
            description=description,
            error="Please enter a valid date in YYYY-MM-DD format.",
        )

    if len(description) > 255:
        return render_template(
            "add_expense.html",
            categories=EXPENSE_CATEGORIES,
            amount=amount_value,
            category_value=category,
            date_value=date_value,
            description=description,
            error="Description must be 255 characters or fewer.",
        )

    try:
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, float(amount), category, date_value, description),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return render_template(
            "add_expense.html",
            categories=EXPENSE_CATEGORIES,
            amount=amount_value,
            category_value=category,
            date_value=date_value,
            description=description,
            error="The expense could not be added.",
        )

    return redirect(url_for("profile"))


@app.route("/expenses/<int:id>/edit", methods=["GET", "POST"])
def edit_expense(id):
    user_id = session.get("user_id")
    if user_id is None:
        return redirect(url_for("login"))

    db = get_db()
    user = db.execute(
        "SELECT id FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if user is None:
        session.clear()
        return redirect(url_for("login"))

    expense = db.execute(
        "SELECT id, amount, category, date, description "
        "FROM expenses WHERE id = ? AND user_id = ?",
        (id, user_id),
    ).fetchone()
    if expense is None:
        return "Expense not found", 404

    if request.method == "GET":
        return render_template(
            "edit_expense.html",
            expense=expense,
            categories=EXPENSE_CATEGORIES,
            error=None,
        )

    amount_value = request.form.get("amount", "").strip()
    category = request.form.get("category", "").strip()
    date_value = request.form.get("date", "").strip()
    description = request.form.get("description", "").strip()

    try:
        amount = Decimal(amount_value)
    except (InvalidOperation, ValueError):
        amount = None

    if amount is None or not amount.is_finite() or amount <= 0:
        return render_template(
            "edit_expense.html",
            expense=expense,
            categories=EXPENSE_CATEGORIES,
            amount=amount_value,
            category_value=category,
            date_value=date_value,
            description=description,
            error="Please enter an amount greater than zero.",
        )

    if category not in EXPENSE_CATEGORIES:
        return render_template(
            "edit_expense.html",
            expense=expense,
            categories=EXPENSE_CATEGORIES,
            amount=amount_value,
            category_value=category,
            date_value=date_value,
            description=description,
            error="Please select a valid category.",
        )

    if not date_value:
        return render_template(
            "edit_expense.html",
            expense=expense,
            categories=EXPENSE_CATEGORIES,
            amount=amount_value,
            category_value=category,
            date_value=date_value,
            description=description,
            error="Please enter a valid date in YYYY-MM-DD format.",
        )

    try:
        parsed_date = datetime.strptime(date_value, "%Y-%m-%d")
        if parsed_date.strftime("%Y-%m-%d") != date_value:
            raise ValueError
    except ValueError:
        return render_template(
            "edit_expense.html",
            expense=expense,
            categories=EXPENSE_CATEGORIES,
            amount=amount_value,
            category_value=category,
            date_value=date_value,
            description=description,
            error="Please enter a valid date in YYYY-MM-DD format.",
        )

    if len(description) > 255:
        return render_template(
            "edit_expense.html",
            expense=expense,
            categories=EXPENSE_CATEGORIES,
            amount=amount_value,
            category_value=category,
            date_value=date_value,
            description=description,
            error="Description must be 255 characters or fewer.",
        )

    try:
        db.execute(
            "UPDATE expenses "
            "SET amount = ?, category = ?, date = ?, description = ? "
            "WHERE id = ? AND user_id = ?",
            (float(amount), category, date_value, description, id, user_id),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return render_template(
            "edit_expense.html",
            expense=expense,
            categories=EXPENSE_CATEGORIES,
            amount=amount_value,
            category_value=category,
            date_value=date_value,
            description=description,
            error="The expense could not be updated.",
        )

    return redirect(url_for("profile"))


@app.route("/expenses/<int:id>/delete", methods=["POST"])
def delete_expense(id):
    user_id = session.get("user_id")
    if user_id is None:
        return redirect(url_for("login"))

    db = get_db()
    user = db.execute(
        "SELECT id FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if user is None:
        session.clear()
        return redirect(url_for("login"))

    expense = db.execute(
        "SELECT id FROM expenses WHERE id = ? AND user_id = ?",
        (id, user_id),
    ).fetchone()
    if expense is None:
        return "Expense not found", 404

    try:
        db.execute(
            "DELETE FROM expenses WHERE id = ? AND user_id = ?",
            (id, user_id),
        )
        db.commit()
    except sqlite3.Error:
        db.rollback()
        return "The expense could not be deleted.", 500

    return redirect(url_for("profile"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5001"))
    app.run(debug=True, host="0.0.0.0", port=port)
