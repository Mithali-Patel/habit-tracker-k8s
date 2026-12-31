import sqlite3
from datetime import date, timedelta
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)
DB_PATH = "habits.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT DEFAULT 'General',
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS checkins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                habit_id INTEGER NOT NULL,
                check_date TEXT NOT NULL,
                UNIQUE(habit_id, check_date),
                FOREIGN KEY (habit_id) REFERENCES habits (id) ON DELETE CASCADE
            )
        """)


def calculate_streak(dates_set, today):
    """Count consecutive days completed ending today or yesterday."""
    streak = 0
    cursor = today if today.isoformat() in dates_set else today - timedelta(days=1)
    while cursor.isoformat() in dates_set:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


@app.route("/")
def index():
    today = date.today()
    last_7_days = [today - timedelta(days=i) for i in range(6, -1, -1)]

    with get_db() as conn:
        raw_habits = conn.execute("SELECT * FROM habits ORDER BY id DESC").fetchall()
        raw_checkins = conn.execute("SELECT habit_id, check_date FROM checkins").fetchall()

    # Map habit_id -> set of completed ISO date strings
    checkin_map = {}
    for row in raw_checkins:
        checkin_map.setdefault(row["habit_id"], set()).add(row["check_date"])

    habits = []
    today_done = 0

    for h in raw_habits:
        dates = checkin_map.get(h["id"], set())
        streak = calculate_streak(dates, today)
        week_status = [
            {
                "date": d.isoformat(),
                "label": d.strftime("%a"),
                "day": d.strftime("%d"),
                "done": d.isoformat() in dates,
                "is_today": d == today,
            }
            for d in last_7_days
        ]
        week_done = sum(1 for day in week_status if day["done"])
        completion_pct = round((week_done / 7) * 100)

        if today.isoformat() in dates:
            today_done += 1

        habits.append({
            "id": h["id"],
            "name": h["name"],
            "category": h["category"],
            "streak": streak,
            "week_status": week_status,
            "completion_pct": completion_pct,
        })

    summary = {
        "total": len(habits),
        "today_done": today_done,
        "best_streak": max((h["streak"] for h in habits), default=0),
    }

    return render_template("index.html", habits=habits, last_7_days=last_7_days, summary=summary)


@app.route("/add", methods=["POST"])
def add_habit():
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "General").strip()
    if name:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO habits (name, category, created_at) VALUES (?, ?, ?)",
                (name, category, date.today().isoformat()),
            )
    return redirect(url_for("index"))


@app.route("/toggle/<int:habit_id>/<check_date>", methods=["POST"])
def toggle_habit(habit_id, check_date):
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM checkins WHERE habit_id = ? AND check_date = ?",
            (habit_id, check_date),
        ).fetchone()
        if existing:
            conn.execute("DELETE FROM checkins WHERE id = ?", (existing["id"],))
        else:
            conn.execute(
                "INSERT INTO checkins (habit_id, check_date) VALUES (?, ?)",
                (habit_id, check_date),
            )
    return redirect(url_for("index"))


@app.route("/delete/<int:habit_id>", methods=["POST"])
def delete_habit(habit_id):
    with get_db() as conn:
        conn.execute("DELETE FROM checkins WHERE habit_id = ?", (habit_id,))
        conn.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)

