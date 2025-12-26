import sqlite3
from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = "supersecretkey"


# ---------- DATABASE ----------
def get_db():
    conn = sqlite3.connect("expenses.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            amount REAL,
            category TEXT,
            date TEXT,
            user_id INTEGER,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()


# ---------- LOGIN CHECK (FROM check_user.py) ----------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated_function


# ---------- AUTH ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, password)
            )
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return "Username already exists"
        conn.close()
        return redirect("/login")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username=?",
            (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            return redirect("/")

        return "Invalid username or password"

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ---------- EXPENSE ----------
@app.route("/")
@login_required
def index():
    return render_template("index.html")


@app.route("/add", methods=["POST"])
@login_required
def add():
    conn = get_db()
    conn.execute(
        """
        INSERT INTO expenses (title, amount, category, date, user_id)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            request.form["title"],
            request.form["amount"],
            request.form["category"],
            request.form["date"],
            session["user_id"]
        )
    )
    conn.commit()
    conn.close()
    return redirect("/report")


@app.route("/report")
@login_required
def report():
    conn = get_db()

    expenses = conn.execute(
        "SELECT * FROM expenses WHERE user_id=?",
        (session["user_id"],)
    ).fetchall()

    monthly = conn.execute("""
        SELECT substr(date,1,7) AS month, SUM(amount)
        FROM expenses
        WHERE user_id=?
        GROUP BY month
    """, (session["user_id"],)).fetchall()

    category = conn.execute("""
        SELECT category, SUM(amount)
        FROM expenses
        WHERE user_id=?
        GROUP BY category
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template(
        "report.html",
        expenses=expenses,
        monthly=monthly,
        category=category
    )


@app.route("/delete/<int:id>")
@login_required
def delete(id):
    conn = get_db()
    conn.execute(
        "DELETE FROM expenses WHERE id=? AND user_id=?",
        (id, session["user_id"])
    )
    conn.commit()
    conn.close()
    return redirect("/report")


@app.route("/edit/<int:id>", methods=["GET", "POST"])
@login_required
def edit(id):
    conn = get_db()

    if request.method == "POST":
        conn.execute("""
            UPDATE expenses
            SET title=?, amount=?, category=?, date=?
            WHERE id=? AND user_id=?
        """, (
            request.form["title"],
            request.form["amount"],
            request.form["category"],
            request.form["date"],
            id,
            session["user_id"]
        ))
        conn.commit()
        conn.close()
        return redirect("/report")

    expense = conn.execute(
        "SELECT * FROM expenses WHERE id=? AND user_id=?",
        (id, session["user_id"])
    ).fetchone()

    conn.close()
    return render_template("edit.html", e=expense)


# ---------- RUN ----------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
