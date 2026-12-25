"""Register, login and logout."""
import mysql.connector
from flask import (Blueprint, flash, g, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from models import user_model
from routes.validators import validate_registration

auth_bp = Blueprint("auth", __name__)

FIELDS = ("full_name", "email", "mobile", "date_of_birth", "gender", "address")


@auth_bp.before_app_request
def load_user():
    """Before every page, find out who is logged in."""
    g.user = None
    user_id = session.get("user_id")
    if user_id and request.endpoint != "static":
        user = user_model.find_by_id(user_id)
        if user and user["is_active"]:
            g.user = user


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    form = {}
    if request.method == "POST":
        form = {name: request.form.get(name, "").strip() for name in FIELDS}
        form["email"] = form["email"].lower()
        password = request.form.get("password", "")
        errors = validate_registration(form, password,
                                       request.form.get("confirm_password", ""))
        if not errors:
            try:
                user_model.create_patient(form, generate_password_hash(password))
                flash("Registration successful. Please log in.", "success")
                return redirect(url_for("auth.login"))
            except mysql.connector.IntegrityError as error:
                if error.errno != 1062:      # 1062 = duplicate value
                    raise
                errors = ["An account with this email or mobile already exists."]
        for message in errors:
            flash(message, "danger")
    return render_template("register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = user_model.find_by_email(email)
        if (user and user["is_active"] and check_password_hash(
                user["password_hash"], request.form.get("password", ""))):
            session.clear()                  # start a fresh session
            session.permanent = True
            session["user_id"] = user["user_id"]
            return redirect(url_for("main.dashboard"))
        flash("Wrong email or password.", "danger")
    return render_template("login.html", email=email)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have logged out.", "info")
    return redirect(url_for("main.home"))
