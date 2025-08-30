from flask import Flask, render_template, redirect, url_for, request, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, login_user, logout_user, login_required,
    UserMixin, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
from flask_migrate import Migrate



app = Flask(__name__)

# ----- Config -----
app.config["SECRET_KEY"] = "supersecretkey-change-me"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///complaints.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# ----- Init -----
db = SQLAlchemy(app)
migrate = Migrate(app, db)
login_manager = LoginManager(app)
login_manager.login_view = "login"

# ----- Models -----
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120))
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="user")  # "user" or "admin"
    complaints = db.relationship("Complaint", backref="user", lazy=True)

    def set_password(self, pw: str):
        self.password = generate_password_hash(pw)

    def check_password(self, pw: str) -> bool:
        return check_password_hash(self.password, pw)


class Complaint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    description = db.Column(db.Text)
    status = db.Column(db.String(50), default="Pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)  # 👈 Fix
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ----- Helpers -----
def admin_required(f):
    @wraps(f)
    def _wrap(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "admin":
            abort(403)
        return f(*args, **kwargs)
    return _wrap

# ----- Routes -----
@app.route("/")
def home():
    return render_template("home.html", title="Home")

# ---- Auth ----
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for("register"))
        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "error")
            return redirect(url_for("register"))

        u = User(name=name, email=email)
        u.set_password(password)
        db.session.add(u)
        db.session.commit()
        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html", title="Register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash("Welcome back!", "success")
            return redirect(url_for("admin_dashboard" if user.role == "admin" else "dashboard"))
        flash("Invalid email or password.", "error")
    return render_template("login.html", title="Login")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", "info")
    return redirect(url_for("home"))

# ---- User area ----
@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role == "admin":
        return redirect(url_for("admin_dashboard"))
    complaints = Complaint.query.filter_by(user_id=current_user.id).order_by(Complaint.created_at.desc()).all()
    return render_template("dashboard.html", complaints=complaints, title="Your Complaints")

@app.route("/complaint/new", methods=["GET", "POST"])
@login_required
def new_complaint():
    if current_user.role == "admin":
        abort(403)  # admin cannot add complaints
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        if not title or not description:
            flash("Please provide a title and description.", "error")
            return redirect(url_for("new_complaint"))
        c = Complaint(title=title, description=description, user_id=current_user.id)
        db.session.add(c)
        db.session.commit()
        flash("Complaint submitted.", "success")
        return redirect(url_for("dashboard"))
    return render_template("complaint_form.html", title="New Complaint")

# ---- Admin area ----
@app.route("/admin/dashboard")
@login_required
@admin_required
def admin_dashboard():
    complaints = Complaint.query.order_by(Complaint.created_at.desc()).all()
    return render_template("admin_dashboard.html", complaints=complaints, title="Admin Dashboard")

@app.route("/admin/update/<int:complaint_id>/<status>")
@login_required
@admin_required
def update_complaint(complaint_id, status):
    allowed = {"Pending", "In Progress", "Resolved"}
    if status not in allowed:
        flash("Invalid status.", "error")
        return redirect(url_for("admin_dashboard"))
    complaint = Complaint.query.get_or_404(complaint_id)
    complaint.status = status
    db.session.commit()
    flash(f"Updated complaint #{complaint.id} to '{status}'.", "info")
    return redirect(url_for("admin_dashboard"))

# ---- Boot ----
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
