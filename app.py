from flask import Flask, render_template, request, redirect
import sqlite3

app = Flask(__name__)

def get_db():
    return sqlite3.connect("expenses.db")

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            amount REAL,
            category TEXT,
            date TEXT
        )
    """)
    conn.commit()
    conn.close()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/add", methods=["POST"])
def add():
    data = (
        request.form["title"],
        request.form["amount"],
        request.form["category"],
        request.form["date"]
    )
    conn = get_db()
    conn.execute("INSERT INTO expenses VALUES (NULL,?,?,?,?)", data)
    conn.commit()
    conn.close()
    return redirect("/report")

@app.route("/report")
def report():
    conn = get_db()
    cur = conn.cursor()

    expenses = cur.execute("SELECT * FROM expenses").fetchall()

    monthly = cur.execute("""
        SELECT substr(date,1,7) AS month, SUM(amount)
        FROM expenses GROUP BY month
    """).fetchall()

    category = cur.execute("""
        SELECT category, SUM(amount)
        FROM expenses GROUP BY category
    """).fetchall()

    conn.close()
    return render_template(
        "report.html",
        expenses=expenses,
        monthly=monthly,
        category=category
    )

@app.route("/delete/<int:id>")
def delete(id):
    conn = get_db()
    conn.execute("DELETE FROM expenses WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect("/report")

@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    conn = get_db()
    cur = conn.cursor()

    if request.method == "POST":
        cur.execute("""
            UPDATE expenses
            SET title=?, amount=?, category=?, date=?
            WHERE id=?
        """, (
            request.form["title"],
            request.form["amount"],
            request.form["category"],
            request.form["date"],
            id
        ))
        conn.commit()
        conn.close()
        return redirect("/report")

    expense = cur.execute("SELECT * FROM expenses WHERE id=?", (id,)).fetchone()
    conn.close()
    return render_template("edit.html", e=expense)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
