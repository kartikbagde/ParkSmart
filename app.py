from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "super_secret_key"

# -------------------------
# MySQL CONFIG
# -------------------------
app.config["MYSQL_HOST"] = "localhost"
app.config["MYSQL_USER"] = "root"
app.config["MYSQL_PASSWORD"] = "root"
app.config["MYSQL_DB"] = "parksmart"

mysql = MySQL(app)

# -------------------------
# LOGIN REQUIRED DECORATOR
# -------------------------
def login_required(func):
    def wrapper(*args, **kwargs):
        if "username" not in session:
            flash("Please login first")
            return redirect(url_for("login_page"))
        return func(*args, **kwargs)
    wrapper.__name__ = func.__name__
    return wrapper

# -------------------------
# SIGNUP
# -------------------------
@app.route("/signup_page", methods=["GET", "POST"])
def signup_page():
    if "username" in session:
        return redirect(url_for("main"))
    if request.method == "POST":
        username = request.form["username"]
        phone = request.form["phone"]
        email = request.form["email"]
        password = request.form["password"]

        cur = mysql.connection.cursor()
        # check phone
        cur.execute("SELECT id FROM users WHERE phone=%s", (phone,))
        if cur.fetchone():
            cur.close()
            flash("Phone number already registered!")
            return redirect(url_for("signup_page"))
        # check username
        cur.execute("SELECT id FROM users WHERE username=%s", (username,))
        if cur.fetchone():
            cur.close()
            flash("Username already taken!")
            return redirect(url_for("signup_page"))
        # check email
        cur.execute("SELECT id FROM users WHERE email=%s", (email,))
        if cur.fetchone():
            cur.close()
            flash("Email already registered!")
            return redirect(url_for("signup_page"))

        hashed_pass = generate_password_hash(password)
        cur.execute(
            "INSERT INTO users (username, phone, email, password) VALUES (%s,%s,%s,%s)",
            (username, phone, email, hashed_pass)
        )
        mysql.connection.commit()
        cur.close()
        flash("Account created successfully! Please login.")
        return redirect(url_for("login_page"))

    return render_template("signup.html")

# -------------------------
# LOGIN
# -------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE username=%s", (username,))
        user = cur.fetchone()
        cur.close()

        if user and check_password_hash(user[4], password):
            session["username"] = user[1]
            session["email"] = user[3]
            session["phone"] = user[2]
            session["user_id"] = user[0]
            return redirect(url_for("main"))
        else:
            flash("Incorrect username or password")
            return redirect(url_for("login"))
    return render_template("login.html")

# -------------------------
# LOGOUT
# -------------------------
@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully")
    return redirect(url_for("login_page"))

# -------------------------
# LOGIN PAGE
# -------------------------
@app.route("/")
def login_page():
    if "username" in session:
        return redirect(url_for("main"))
    return render_template("login.html")

# -------------------------
# MAIN PAGE
# -------------------------
@app.route("/main")
@login_required
def main():
    return render_template(
        "main.html",
        username=session["username"],
        email=session["email"],
        phone=session["phone"]
    )

# -------------------------
# ADMIN DASHBOARD
# -------------------------
@app.route("/admin")
def admin_home():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, username, email, phone FROM users")
    all_users = cur.fetchall()
    cur.close()
    return render_template("admin.html", users=all_users)

# -------------------------
# CAMPUS PAGES
# -------------------------
@app.route("/ghr_sadar")
@login_required
def ghr_sadar():
    return render_template("ghr_sadar.html")

@app.route("/ghr_wadi")
@login_required
def ghr_wadi():
    return render_template("ghr_wadi.html")

@app.route("/ghr_dighdoh")
@login_required
def ghr_dighdoh():
    return render_template("ghr_dighdoh.html")

# -------------------------
# HELPER: get table by campus
# -------------------------
def get_table_name(campus):
    campus = campus.strip().lower()
    mapping = {
        "gh raisoni wadi": "ghr_wadi_bookings",
        "gh raisoni sadar": "ghr_sadar_bookings",
        "gh raisoni dighdoh": "ghr_dighdoh_bookings"
    }
    return mapping.get(campus)

# -------------------------
# BOOK SLOT AJAX
# -------------------------
@app.route("/book_slot", methods=["POST"])
@login_required
def book_slot():
    data = request.json
    slot_id = data.get("slot_id")
    campus = data.get("campus")
    table = get_table_name(campus)
    if not table:
        return jsonify({"status": "error", "message": "Invalid campus"})

    username = session["username"]
    phone = session["phone"]

    cur = mysql.connection.cursor()
    # Prevent double-booking
    cur.execute(f"SELECT id FROM {table} WHERE slot_id=%s", (slot_id,))
    if cur.fetchone():
        cur.close()
        return jsonify({"status": "error", "message": f"{slot_id} is already booked"})

    # Insert booking
    cur.execute(
        f"INSERT INTO {table} (slot_id, username, phone, campus) VALUES (%s,%s,%s,%s)",
        (slot_id, username, phone, campus)
    )
    mysql.connection.commit()
    cur.close()

    return jsonify({"status": "success", "message": f"Slot {slot_id} successfully booked!"})

# -------------------------
# GET BOOKED SLOTS AJAX
# -------------------------
@app.route("/get_booked_slots", methods=["POST"])
@login_required
def get_booked_slots():
    data = request.json
    campus = data.get("campus")
    table = get_table_name(campus)
    if not table:
        return jsonify([])

    cur = mysql.connection.cursor()
    cur.execute(f"SELECT slot_id FROM {table}")
    booked_slots = [row[0] for row in cur.fetchall()]
    cur.close()
    return jsonify(booked_slots)

# -------------------------
# dashboard APP
# -------------------------
@app.route("/dashboard")
@login_required
def user_dashboard():
    username = session["username"]
    campuses = {
        "GH Raisoni Wadi": "ghr_wadi_bookings",
        "GH Raisoni Sadar": "ghr_sadar_bookings",
        "GH Raisoni Dighdoh": "ghr_dighdoh_bookings"
    }

    user_bookings = {}
    cur = mysql.connection.cursor()
    for campus_name, table in campuses.items():
        try:
            cur.execute(f"SELECT slot_id, booked_at FROM {table} WHERE username=%s", (username,))
            user_bookings[campus_name] = cur.fetchall()
        except Exception as e:
            print(f"Error fetching from {table}: {e}")
            user_bookings[campus_name] = []
    cur.close()

    return render_template("dashboard.html", user_bookings=user_bookings)




# -------------------------
# RUN APP
# -------------------------
if __name__ == "__main__":
    app.run(debug=True)
