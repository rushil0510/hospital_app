"""Home page and dashboards."""
from flask import Blueprint, g, redirect, render_template, url_for

from routes.decorators import role_required

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    return render_template("home.html")


@main_bp.route("/dashboard")
@role_required("admin", "doctor", "patient")
def dashboard():
    return redirect(url_for(f"main.{g.user['role']}_dashboard"))


@main_bp.route("/patient")
@role_required("patient")
def patient_dashboard():
    return render_template("dashboard.html", title="Patient Dashboard")


@main_bp.route("/doctor")
@role_required("doctor")
def doctor_dashboard():
    return redirect(url_for("doctor.appointments"))


@main_bp.route("/admin")
@role_required("admin")
def admin_dashboard():
    return redirect(url_for("admin.dashboard"))
