from flask import Flask, render_template, request, redirect, url_for, session, flash
from pathlib import Path
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import math

app = Flask(__name__)
app.secret_key = "replace-this-secret-before-deployment"
DB_PATH = Path(__file__).with_name("lifesaver.db")

BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]

# Approximate map points for the student demonstration.
# Stock values are SAMPLE data, not official hospital inventory.
HOSPITALS = [
    ("Kokilaben Dhirubhai Ambani Hospital", "Four Bungalows, Andheri West, Mumbai", "Andheri West", 19.1310, 72.8250),
    ("P. D. Hinduja Hospital", "Veer Savarkar Marg, Mahim, Mumbai", "Mahim", 19.0370, 72.8400),
    ("Lilavati Hospital", "Bandra Reclamation, Bandra West, Mumbai", "Bandra West", 19.0500, 72.8290),
    ("KEM Hospital", "Acharya Donde Marg, Parel, Mumbai", "Parel", 19.0010, 72.8420),
    ("Jaslok Hospital", "Pedder Road, Mumbai", "Pedder Road", 18.9710, 72.8090),
    ("Bombay Hospital", "Marine Lines, Mumbai", "Marine Lines", 18.9430, 72.8260),
    ("Nanavati Max Hospital", "Vile Parle West, Mumbai", "Vile Parle West", 19.1000, 72.8430),
    ("Fortis Hospital, Mulund", "Mulund Goregaon Link Road, Mulund West", "Mulund West", 19.1720, 72.9560),
    ("Apollo Hospitals, Navi Mumbai", "Parsik Hill Road, CBD Belapur, Navi Mumbai", "Belapur", 19.0170, 73.0390),
    ("Dr. L. H. Hiranandani Hospital", "Hiranandani Gardens, Powai, Mumbai", "Powai", 19.1180, 72.9060),
]
# Hospital contact / main switchboard numbers
CONTACT_NUMBERS = {
    "Kokilaben Dhirubhai Ambani Hospital": "+91 22 3066 6666",
    "P. D. Hinduja Hospital": "+91 22 2444 9199",
    "Lilavati Hospital": "+91 22 2675 1000",
    "KEM Hospital": "+91 22 2413 6051",
    "Jaslok Hospital": "+91 22 6657 3333",
    "Bombay Hospital": "+91 22 2206 7676",
    "Nanavati Max Hospital": "+91 22 6836 0000",
    "Fortis Hospital, Mulund": "+91 22 4365 4365",
    "Apollo Hospitals, Navi Mumbai": "Verify branch contact",
    "Dr. L. H. Hiranandani Hospital": "+91 22 7102 3300",
}
# Mira Road / L.R. Tiwari College of Engineering approximate starting point.
COLLEGE = {"name": "L.R. Tiwari College of Engineering", "lat": 19.2813, "lon": 72.8810}

# Area coordinates support a simple nearby-hospital demonstration.
AREAS = {
    "L.R. Tiwari College / Mira Road": (19.2813, 72.8810),
    "Mira Road": (19.2813, 72.8810),
    "Bhayandar": (19.3010, 72.8510),
    "Dahisar": (19.2500, 72.8590),
    "Borivali": (19.2300, 72.8560),
    "Kandivali": (19.2050, 72.8520),
    "Malad": (19.1870, 72.8480),
    "Goregaon": (19.1660, 72.8490),
    "Andheri": (19.1190, 72.8460),
    "Bandra": (19.0540, 72.8400),
    "South Mumbai": (18.9600, 72.8200),
    "Powai": (19.1180, 72.9060),
    "Mulund": (19.1720, 72.9560),
    "Navi Mumbai": (19.0330, 73.0290),
}

# Demo account: username admin1 and password admin1, etc.
# Passwords are stored as hashes, not plain text.
DEMO_PASSWORDS = {f"admin{i}": f"admin{i}" for i in range(1, 11)}


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def distance_km(lat1, lon1, lat2, lon2):
    """Approximate straight-line distance, used only for demo sorting."""
    radius = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(radius * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


def initialize_database():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            address TEXT NOT NULL,
            area TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            phone TEXT NOT NULL DEFAULT 'Please verify with hospital'
        );

        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id INTEGER NOT NULL,
            blood_group TEXT NOT NULL,
            units INTEGER NOT NULL DEFAULT 0 CHECK(units >= 0),
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(facility_id, blood_group),
            FOREIGN KEY(facility_id) REFERENCES facilities(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS staff_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id INTEGER NOT NULL UNIQUE,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            FOREIGN KEY(facility_id) REFERENCES facilities(id) ON DELETE CASCADE
        );
    """)

    for name, address, area, lat, lon in HOSPITALS:
        conn.execute("""
            INSERT OR IGNORE INTO facilities(name, address, area, latitude, longitude)
            VALUES (?, ?, ?, ?, ?)
        """, (name, address, area, lat, lon))

        facility = conn.execute("SELECT id FROM facilities WHERE name = ?", (name,)).fetchone()
        fid = facility["id"]
                # Update contact number for existing and new hospital records
        contact_number = CONTACT_NUMBERS.get(
            name, "Please verify with hospital"
        )

        conn.execute(
            "UPDATE facilities SET phone = ? WHERE id = ?",
            (contact_number, fid)
        )

        # Initialize a zero stock row for each blood group. Staff can enter
        # the current reported quantity from their own hospital dashboard.
        for group in BLOOD_GROUPS:
            conn.execute("""
                INSERT OR IGNORE INTO inventory(facility_id, blood_group, units)
                VALUES (?, ?, 0)
            """, (fid, group))

        username = f"admin{HOSPITALS.index((name, address, area, lat, lon)) + 1}"
        row = conn.execute("SELECT id FROM staff_users WHERE username = ?", (username,)).fetchone()
        if not row:
            conn.execute("""
                INSERT INTO staff_users(facility_id, username, password_hash)
                VALUES (?, ?, ?)
            """, (fid, username, generate_password_hash(DEMO_PASSWORDS[username])))

    conn.commit()
    conn.close()


@app.context_processor
def inject_common():
    conn = get_db()
    menu_hospitals = conn.execute("SELECT id, name FROM facilities ORDER BY name").fetchall()
    conn.close()
    return {"blood_groups": BLOOD_GROUPS, "areas": list(AREAS.keys()),
            "menu_hospitals": menu_hospitals}


@app.route("/hospital/<int:hospital_id>")
def hospital_info(hospital_id):
    conn = get_db()
    hospital = conn.execute("SELECT * FROM facilities WHERE id = ?", (hospital_id,)).fetchone()
    if not hospital:
        conn.close()
        return redirect(url_for("home"))
    stock = conn.execute("""
        SELECT blood_group, units, updated_at FROM inventory
        WHERE facility_id = ? ORDER BY blood_group
    """, (hospital_id,)).fetchall()
    conn.close()
    return render_template("hospital.html", hospital=hospital, stock=stock)


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("staff_logged_in") or not session.get("facility_id"):
            return redirect(url_for("staff_login"))
        return fn(*args, **kwargs)
    return wrapper


@app.route("/")
def home():
    return render_template("home.html", college=COLLEGE["name"])


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/search", methods=["POST"])
def search():
    group = request.form.get("blood_group", "").strip()
    try:
        requested_units = max(1, int(request.form.get("quantity", "1")))
    except (ValueError, TypeError):
        requested_units = 1

    selected_area = request.form.get("location", "").strip()
    if selected_area not in AREAS:
        selected_area = "L.R. Tiwari College / Mira Road"

    user_lat, user_lon = AREAS[selected_area]
    conn = get_db()
    rows = conn.execute("""
        SELECT f.id AS facility_id, f.name, f.address, f.area, f.latitude, f.longitude,
               f.phone, i.blood_group, i.units, i.updated_at
        FROM facilities f
        JOIN inventory i ON i.facility_id = f.id
        WHERE i.blood_group = ? AND i.units >= ?
    """, (group, requested_units)).fetchall()
    conn.close()

    results = []
    for row in rows:
        item = dict(row)
        item["distance"] = distance_km(user_lat, user_lon, item["latitude"], item["longitude"])
        item["maps_url"] = (
            "https://www.google.com/maps/dir/?api=1"
            f"&origin={user_lat},{user_lon}&destination={item['latitude']},{item['longitude']}"
        )
        results.append(item)

    results.sort(key=lambda item: item["distance"])
    return render_template(
        "results.html", results=results, blood_group=group,
        quantity=requested_units, location=selected_area
    )


@app.route("/staff/login", methods=["GET", "POST"])
def staff_login():
    error = None
    selected_hospital = request.form.get("hospital_id", "")

    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        try:
            hospital_id = int(selected_hospital)
        except (ValueError, TypeError):
            hospital_id = 0

        conn = get_db()
        user = conn.execute("""
            SELECT u.id, u.username, u.password_hash, u.facility_id, f.name
            FROM staff_users u
            JOIN facilities f ON f.id = u.facility_id
            WHERE u.username = ? AND u.facility_id = ?
        """, (username, hospital_id)).fetchone()
        hospitals = conn.execute("SELECT id, name FROM facilities ORDER BY name").fetchall()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["staff_logged_in"] = True
            session["staff_user_id"] = user["id"]
            session["facility_id"] = user["facility_id"]
            session["hospital_name"] = user["name"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))

        error = "Login details do not match the selected hospital."
        return render_template("login.html", error=error, hospitals=hospitals,
                               selected_hospital=selected_hospital)

    conn = get_db()
    hospitals = conn.execute("SELECT id, name FROM facilities ORDER BY name").fetchall()
    conn.close()
    return render_template("login.html", error=error, hospitals=hospitals,
                           selected_hospital=selected_hospital)


@app.route("/staff/dashboard")
@login_required
def dashboard():
    conn = get_db()
    stock = conn.execute("""
        SELECT i.id, i.blood_group, i.units, i.updated_at, f.name, f.address
        FROM inventory i
        JOIN facilities f ON f.id = i.facility_id
        WHERE i.facility_id = ?
        ORDER BY CASE i.blood_group
            WHEN 'A+' THEN 1 WHEN 'A-' THEN 2 WHEN 'B+' THEN 3 WHEN 'B-' THEN 4
            WHEN 'AB+' THEN 5 WHEN 'AB-' THEN 6 WHEN 'O+' THEN 7 WHEN 'O-' THEN 8
        END
    """, (session["facility_id"],)).fetchall()
    conn.close()
    return render_template("dashboard.html", stock=stock,
                           hospital_name=session.get("hospital_name"))


@app.route("/staff/update/<int:stock_id>", methods=["POST"])
@login_required
def update_stock(stock_id):
    try:
        units = int(request.form.get("units", "0"))
        if units < 0 or units > 10000:
            raise ValueError
    except (ValueError, TypeError):
        flash("Enter a valid quantity between 0 and 10,000.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.execute("""
        UPDATE inventory
        SET units = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ? AND facility_id = ?
    """, (units, stock_id, session["facility_id"]))
    conn.commit()
    conn.close()

    if cursor.rowcount:
        flash("Blood stock updated successfully.", "success")
    else:
        flash("That stock record does not belong to your account.", "error")
    return redirect(url_for("dashboard"))


@app.route("/staff/logout")
def staff_logout():
    session.clear()
    return redirect(url_for("home"))


# Create tables and demo users when the app is imported by a production server.
initialize_database()

if __name__ == "__main__":
    app.run(debug=True)
