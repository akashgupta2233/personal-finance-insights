from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import LoginManager, UserMixin, current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import execute, fetch_one

auth_bp = Blueprint("auth", __name__)
login_manager = LoginManager()


class User(UserMixin):
    def __init__(self, id, username, role, budget_limit, password_hash):
        self.id = id
        self.username = username
        self.role = role
        self.budget_limit = float(budget_limit or 0)
        self.password_hash = password_hash

    def get_id(self):
        return str(self.id)


def role_required(required_role):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role != required_role:
                flash("You are not authorized to view that page.", "warning")
                return redirect(url_for("finance.dashboard"))
            return fn(*args, **kwargs)

        return wrapped

    return decorator


@login_manager.user_loader
def load_user(user_id):
    user = fetch_one("SELECT * FROM Users WHERE id = ?", (user_id,))
    if not user:
        return None
    return User(
        id=user["id"],
        username=user["username"],
        role=user["role"],
        budget_limit=user.get("budget_limit") or 0,
        password_hash=user["password_hash"],
    )


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("finance.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        user = fetch_one("SELECT * FROM Users WHERE username = ?", (username,))
        if user and check_password_hash(user["password_hash"], password):
            login_user(
                User(
                    id=user["id"],
                    username=user["username"],
                    role=user["role"],
                    budget_limit=user.get("budget_limit") or 0,
                    password_hash=user["password_hash"],
                )
            )
            flash("Logged in successfully.", "success")
            return redirect(url_for("finance.dashboard"))
        flash("Invalid credentials.", "danger")
    return render_template("login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/register", methods=["GET", "POST"])
@login_required
def register():
    if current_user.role != "admin":
        flash("Only administrators can invite new users.", "warning")
        return redirect(url_for("finance.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        role = request.form.get("role", "user").strip()
        budget_limit_input = request.form.get("budget_limit", current_user.budget_limit)
        if not username or not password:
            flash("Username and password are required.", "danger")
            return render_template("register.html")

        existing = fetch_one("SELECT * FROM Users WHERE username = ?", (username,))
        if existing:
            flash("Username already exists.", "danger")
            return render_template("register.html")

        password_hash = generate_password_hash(password)
        try:
            budget_value = float(budget_limit_input)
        except (TypeError, ValueError):
            budget_value = current_user.budget_limit
        execute(
            "INSERT INTO Users (username, password_hash, role, budget_limit) VALUES (?, ?, ?, ?)",
            (username, password_hash, role if role in ("user", "admin") else "user", budget_value),
        )
        flash("User registered.", "success")
        return redirect(url_for("finance.dashboard"))

    return render_template("register.html")
