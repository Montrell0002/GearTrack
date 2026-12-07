import csv
import io
import os
import secrets
import sqlite3
from datetime import date, datetime
from pathlib import Path

from flask import Flask, abort, flash, jsonify, make_response, redirect, render_template, request, session, url_for
DEFAULT_DB = Path(__file__).resolve().parent / "geartrack.db"
DATABASE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "geartrack.db"
)

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "development-key-change-me"),
        DATABASE=os.environ.get("DATABASE_PATH", str(DEFAULT_DB)),
    )
    if test_config:
        app.config.update(test_config)

    def db_connect():
        conn = sqlite3.connect(app.config["DATABASE"])
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def initialize_database():
        conn = db_connect()
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS equipment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_tag TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            condition TEXT NOT NULL DEFAULT 'Good',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS checkouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            equipment_id INTEGER NOT NULL REFERENCES equipment(id),
            borrower_name TEXT NOT NULL,
            borrower_email TEXT NOT NULL,
            checkout_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            returned_date TEXT DEFAULT NULL
        );
        """)
        conn.commit()
        conn.close()

    def token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_urlsafe(32)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = token

    @app.before_request
    def csrf_guard():
        if request.method == "POST":
            if not request.form.get("_csrf_token") or request.form.get("_csrf_token") != session.get("_csrf"):
                abort(400, description="Invalid security token. Refresh the page and try again.")

    @app.get("/")
    def dashboard():
        q = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        availability = request.args.get("availability", "all")
        conn = db_connect()
        filters, params = [], []
        if q:
            filters.append("(e.name LIKE ? OR e.asset_tag LIKE ? OR e.category LIKE ?)")
            params.extend([f"%{q}%"] * 3)
        if category:
            filters.append("e.category = ?")
            params.append(category)
        where = (" WHERE " + " AND ".join(filters)) if filters else ""
        rows = conn.execute("""
            SELECT e.*,
              (SELECT c.id FROM checkouts c
               WHERE c.equipment_id=e.id AND c.returned_date IS NULL
               ORDER BY c.id DESC LIMIT 1) AS active_checkout_id,
              (SELECT c.due_date FROM checkouts c
               WHERE c.equipment_id=e.id AND c.returned_date IS NULL
               ORDER BY c.id DESC LIMIT 1) AS due_date
            FROM equipment e
        """ + where + " ORDER BY e.name COLLATE NOCASE", params).fetchall()
        if availability == "available":
            rows = [r for r in rows if r["active_checkout_id"] is None]
        elif availability == "checked_out":
            rows = [r for r in rows if r["active_checkout_id"] is not None]
        stats = conn.execute("""
            SELECT COUNT(*) AS total,
              SUM(CASE WHEN c.id IS NULL THEN 1 ELSE 0 END) AS available,
              SUM(CASE WHEN c.id IS NOT NULL THEN 1 ELSE 0 END) AS checked_out
            FROM equipment e
            LEFT JOIN checkouts c ON c.equipment_id=e.id AND c.returned_date IS NULL
        """).fetchone()
        categories = conn.execute("SELECT DISTINCT category FROM equipment ORDER BY category").fetchall()
        overdue = conn.execute("""
            SELECT COUNT(*) AS count FROM checkouts
            WHERE returned_date IS NULL AND due_date < ?
        """, (date.today().isoformat(),)).fetchone()["count"]
        conn.close()
        return render_template("dashboard.html", equipment=rows, stats=stats,
                               categories=categories, q=q, selected_category=category,
                               availability=availability, overdue=overdue, today=date.today().isoformat())

    @app.route("/equipment/new", methods=["GET", "POST"])
    def add_equipment():
        if request.method == "POST":
            asset_tag = request.form.get("asset_tag", "").strip().upper()
            name = request.form.get("name", "").strip()
            category = request.form.get("category", "").strip()
            condition = request.form.get("condition", "Good").strip()
            notes = request.form.get("notes", "").strip()
            if not asset_tag or not name or not category:
                flash("Asset tag, equipment name, and category are required.", "error")
                return render_template("equipment_form.html", item=None)
            conn = db_connect()
            try:
                conn.execute("""INSERT INTO equipment
                    (asset_tag,name,category,condition,notes,created_at)
                    VALUES (?,?,?,?,?,?)""",
                    (asset_tag,name,category,condition,notes,datetime.utcnow().isoformat(timespec="seconds")))
                conn.commit()
            except sqlite3.IntegrityError:
                conn.close()
                flash("That asset tag already exists. Use a unique tag.", "error")
                return render_template("equipment_form.html", item=None)
            conn.close()
            flash("Equipment added to inventory.", "success")
            return redirect(url_for("dashboard"))
        return render_template("equipment_form.html", item=None)

    @app.route("/equipment/<int:item_id>/edit", methods=["GET", "POST"])
    def edit_equipment(item_id):
        conn = db_connect()
        item = conn.execute("SELECT * FROM equipment WHERE id=?", (item_id,)).fetchone()
        if item is None:
            conn.close()
            abort(404)
        if request.method == "POST":
            asset_tag = request.form.get("asset_tag", "").strip().upper()
            name = request.form.get("name", "").strip()
            category = request.form.get("category", "").strip()
            condition = request.form.get("condition", "Good").strip()
            notes = request.form.get("notes", "").strip()
            if not asset_tag or not name or not category:
                conn.close()
                flash("Asset tag, equipment name, and category are required.", "error")
                return render_template("equipment_form.html", item=item)
            try:
                conn.execute("""UPDATE equipment SET asset_tag=?,name=?,category=?,condition=?,notes=?
                                WHERE id=?""",
                             (asset_tag,name,category,condition,notes,item_id))
                conn.commit()
            except sqlite3.IntegrityError:
                conn.close()
                flash("That asset tag is already assigned to another item.", "error")
                return render_template("equipment_form.html", item=item)
            conn.close()
            flash("Equipment details updated.", "success")
            return redirect(url_for("dashboard"))
        conn.close()
        return render_template("equipment_form.html", item=item)

    @app.route("/checkout/<int:item_id>", methods=["GET", "POST"])
    def checkout(item_id):
        conn = db_connect()
        item = conn.execute("SELECT * FROM equipment WHERE id=?", (item_id,)).fetchone()
        if item is None:
            conn.close()
            abort(404)
        active = conn.execute("SELECT id FROM checkouts WHERE equipment_id=? AND returned_date IS NULL",
                              (item_id,)).fetchone()
        if active:
            conn.close()
            flash("This item is already checked out.", "error")
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            borrower = request.form.get("borrower_name", "").strip()
            email = request.form.get("borrower_email", "").strip()
            checkout_date = request.form.get("checkout_date", "").strip()
            due_date = request.form.get("due_date", "").strip()
            try:
                start = date.fromisoformat(checkout_date)
                due = date.fromisoformat(due_date)
                valid_dates = due >= start
            except ValueError:
                valid_dates = False
            if not borrower or not email or not valid_dates:
                conn.close()
                flash("Enter borrower details and valid dates. Due date cannot precede checkout date.", "error")
                return render_template("checkout_form.html", item=item, today=date.today().isoformat())
            conn.execute("""INSERT INTO checkouts
                (equipment_id,borrower_name,borrower_email,checkout_date,due_date)
                VALUES (?,?,?,?,?)""", (item_id,borrower,email,checkout_date,due_date))
            conn.commit()
            conn.close()
            flash("Equipment checkout recorded.", "success")
            return redirect(url_for("dashboard"))
        conn.close()
        return render_template("checkout_form.html", item=item, today=date.today().isoformat())

    @app.post("/return/<int:checkout_id>")
    def return_item(checkout_id):
        conn = db_connect()
        row = conn.execute("SELECT * FROM checkouts WHERE id=?", (checkout_id,)).fetchone()
        if row is None:
            conn.close()
            abort(404)
        if row["returned_date"] is None:
            conn.execute("UPDATE checkouts SET returned_date=? WHERE id=?",
                         (date.today().isoformat(), checkout_id))
            conn.commit()
        conn.close()
        flash("Equipment return recorded.", "success")
        return redirect(url_for("dashboard"))

    @app.get("/history")
    def history():
        conn = db_connect()
        rows = conn.execute("""
            SELECT c.*, e.asset_tag, e.name AS equipment_name
            FROM checkouts c JOIN equipment e ON e.id=c.equipment_id
            ORDER BY c.id DESC
        """).fetchall()
        conn.close()
        return render_template("history.html", checkouts=rows, today=date.today().isoformat())

    @app.get("/export.csv")
    def export_csv():
        conn = db_connect()
        rows = conn.execute("""
            SELECT e.asset_tag,e.name,e.category,e.condition,
                   c.borrower_name,c.borrower_email,c.checkout_date,c.due_date,c.returned_date
            FROM equipment e LEFT JOIN checkouts c
              ON c.equipment_id=e.id AND c.returned_date IS NULL
            ORDER BY e.asset_tag
        """).fetchall()
        conn.close()
        stream = io.StringIO()
        writer = csv.writer(stream)
        writer.writerow(["Asset tag","Equipment","Category","Condition","Current borrower",
                         "Borrower email","Checkout date","Due date","Returned date"])
        for r in rows:
            writer.writerow(list(r))
        response = make_response(stream.getvalue())
        response.headers["Content-Type"] = "text/csv; charset=utf-8"
        response.headers["Content-Disposition"] = "attachment; filename=geartrack_inventory.csv"
        return response

    @app.get("/api/equipment")
    def equipment_api():
        conn = db_connect()
        rows = conn.execute("""
            SELECT e.id,e.asset_tag,e.name,e.category,e.condition,
              CASE WHEN c.id IS NULL THEN 'available' ELSE 'checked_out' END AS status,
              c.borrower_name,c.due_date
            FROM equipment e LEFT JOIN checkouts c
              ON c.equipment_id=e.id AND c.returned_date IS NULL
            ORDER BY e.asset_tag
        """).fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])

    with app.app_context():
        initialize_database()
    return app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
