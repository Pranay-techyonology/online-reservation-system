"""
Online Reservation System
A Flask + SQLite web application that lets users register, log in,
browse available services/tables, and make or cancel reservations.
Admin users can view and manage all reservations.
"""

from datetime import datetime, date
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret-key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///reservation.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# ---------------------- Models ---------------------- #

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Service(db.Model):
    """A bookable resource, e.g. a restaurant table, meeting room, or slot."""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(300))
    capacity = db.Column(db.Integer, default=1)


class Reservation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey("service.id"), nullable=False)
    date = db.Column(db.Date, nullable=False)
    time_slot = db.Column(db.String(20), nullable=False)
    party_size = db.Column(db.Integer, default=1)
    status = db.Column(db.String(20), default="confirmed")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", backref="reservations")
    service = db.relationship("Service", backref="reservations")


# ---------------------- Helpers ---------------------- #

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Admin access required.", "danger")
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return wrapper


TIME_SLOTS = ["09:00", "10:00", "11:00", "12:00", "13:00", "14:00",
              "15:00", "16:00", "17:00", "18:00", "19:00", "20:00"]


# ---------------------- Routes ---------------------- #

@app.route("/")
def index():
    services = Service.query.all()
    return render_template("index.html", services=services)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip()
        password = request.form["password"]

        if User.query.filter((User.username == username) | (User.email == email)).first():
            flash("Username or email already taken.", "danger")
            return redirect(url_for("register"))

        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash("Account created. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            session["user_id"] = user.id
            session["username"] = user.username
            session["is_admin"] = user.is_admin
            flash(f"Welcome back, {user.username}!", "success")
            return redirect(url_for("index"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/reserve/<int:service_id>", methods=["GET", "POST"])
@login_required
def reserve(service_id):
    service = Service.query.get_or_404(service_id)

    if request.method == "POST":
        res_date = datetime.strptime(request.form["date"], "%Y-%m-%d").date()
        time_slot = request.form["time_slot"]
        party_size = int(request.form["party_size"])

        if res_date < date.today():
            flash("Cannot book a date in the past.", "danger")
            return redirect(url_for("reserve", service_id=service_id))

        clash = Reservation.query.filter_by(
            service_id=service_id, date=res_date, time_slot=time_slot, status="confirmed"
        ).first()
        if clash:
            flash("That slot is already booked. Please choose another.", "warning")
            return redirect(url_for("reserve", service_id=service_id))

        reservation = Reservation(
            user_id=session["user_id"],
            service_id=service_id,
            date=res_date,
            time_slot=time_slot,
            party_size=party_size,
        )
        db.session.add(reservation)
        db.session.commit()
        flash("Reservation confirmed!", "success")
        return redirect(url_for("my_reservations"))

    return render_template("reserve.html", service=service, time_slots=TIME_SLOTS, today=date.today().isoformat())


@app.route("/my-reservations")
@login_required
def my_reservations():
    reservations = Reservation.query.filter_by(user_id=session["user_id"]).order_by(Reservation.date).all()
    return render_template("reservations.html", reservations=reservations)


@app.route("/cancel/<int:reservation_id>", methods=["POST"])
@login_required
def cancel(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)
    if reservation.user_id != session["user_id"] and not session.get("is_admin"):
        flash("You cannot cancel this reservation.", "danger")
        return redirect(url_for("my_reservations"))

    reservation.status = "cancelled"
    db.session.commit()
    flash("Reservation cancelled.", "info")
    return redirect(url_for("my_reservations"))


@app.route("/admin")
@login_required
@admin_required
def admin_dashboard():
    reservations = Reservation.query.order_by(Reservation.date).all()
    return render_template("dashboard.html", reservations=reservations)


# ---------------------- CLI helpers ---------------------- #

@app.cli.command("init-db")
def init_db():
    """Initialize the database with tables and seed data. Run: flask --app app.py init-db"""
    db.create_all()
    if not Service.query.first():
        db.session.add_all([
            Service(name="Table for 2 (Window)", description="Cozy window-side table", capacity=2),
            Service(name="Table for 4 (Standard)", description="Standard indoor table", capacity=4),
            Service(name="Private Room", description="Private dining room", capacity=8),
        ])
    if not User.query.filter_by(username="admin").first():
        admin = User(username="admin", email="admin@example.com", is_admin=True)
        admin.set_password("admin123")
        db.session.add(admin)
    db.session.commit()
    print("Database initialized with sample services and an admin user (admin / admin123).")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
