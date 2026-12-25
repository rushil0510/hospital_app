"""Admin pages: doctor management and schedules."""
from datetime import date, time

import mysql.connector
from flask import (Blueprint, abort, flash, g, redirect, render_template,
                   request, url_for)
from werkzeug.security import generate_password_hash

from models import doctor_model, report_model
from routes.decorators import role_required
from routes.validators import validate_doctor

STATUSES = ("Confirmed", "Completed", "Cancelled", "No-Show")
admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

FIELDS = ("full_name", "email", "mobile", "specialization", "qualification",
          "experience_years", "consultation_fee")
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def get_or_404(doctor_id):
    doctor = doctor_model.get(doctor_id)
    if doctor is None:
        abort(404)
    return doctor


@admin_bp.route("/doctors")
@role_required("admin")
def doctors():
    return render_template("admin/doctors.html", doctors=doctor_model.list_all())


@admin_bp.route("/doctors/add", methods=["GET", "POST"])
@role_required("admin")
def add_doctor():
    return doctor_form(None)


@admin_bp.route("/doctors/<int:doctor_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def edit_doctor(doctor_id):
    return doctor_form(get_or_404(doctor_id))


def doctor_form(doctor):
    form = doctor or {}
    if request.method == "POST":
        form = {name: request.form.get(name, "").strip() for name in FIELDS}
        form["email"] = form["email"].lower()
        password = request.form.get("password", "")
        errors = validate_doctor(form, password, is_new=doctor is None)
        if not errors:
            password_hash = generate_password_hash(password) if password else None
            try:
                if doctor:
                    doctor_model.update(doctor, form, password_hash)
                else:
                    doctor_model.create(form, password_hash)
                flash("Doctor saved.", "success")
                return redirect(url_for("admin.doctors"))
            except mysql.connector.IntegrityError as error:
                if error.errno != 1062:
                    raise
                errors = ["This email or mobile is already used."]
        for message in errors:
            flash(message, "danger")
    return render_template("admin/doctor_form.html", form=form, doctor=doctor)


@admin_bp.route("/doctors/<int:doctor_id>/toggle", methods=["POST"])
@role_required("admin")
def toggle_doctor(doctor_id):
    doctor = get_or_404(doctor_id)
    doctor_model.set_active(doctor["user_id"], not doctor["is_active"])
    flash("Doctor status changed.", "success")
    return redirect(url_for("admin.doctors"))


@admin_bp.route("/doctors/<int:doctor_id>/delete", methods=["POST"])
@role_required("admin")
def delete_doctor(doctor_id):
    try:
        doctor_model.delete(get_or_404(doctor_id))
        flash("Doctor deleted.", "success")
    except mysql.connector.IntegrityError:
        flash("This doctor has appointments. Deactivate instead.", "warning")
    return redirect(url_for("admin.doctors"))


@admin_bp.route("/doctors/<int:doctor_id>/schedule", methods=["GET", "POST"])
@role_required("admin")
def schedule(doctor_id):
    doctor = get_or_404(doctor_id)
    if request.method == "POST":
        days = sorted({int(d) for d in request.form.getlist("days")
                       if d in [str(i) for i in range(7)]})
        try:
            start = time.fromisoformat(request.form.get("start_time", ""))
            end = time.fromisoformat(request.form.get("end_time", ""))
            slot = int(request.form.get("slot_minutes", ""))
        except ValueError:
            flash("Enter a start time, end time and slot length.", "danger")
            return redirect(url_for("admin.schedule", doctor_id=doctor_id))
        start_min = start.hour * 60 + start.minute
        end_min = end.hour * 60 + end.minute
        if not days:
            flash("Select at least one day.", "danger")
        elif slot not in (10, 15, 20, 30, 45, 60) or end_min - start_min < slot:
            flash("End time must be at least one slot after start time.", "danger")
        else:
            clashes = doctor_model.add_schedule(doctor_id, days, start_min,
                                                end_min, slot)
            if clashes:
                names = ", ".join(DAYS[d] for d in clashes)
                flash(f"Not added for {names}: hours overlap.", "warning")
            if len(clashes) < len(days):
                flash("Schedule saved.", "success")
        return redirect(url_for("admin.schedule", doctor_id=doctor_id))
    return render_template("admin/schedule.html", doctor=doctor, days=DAYS,
                           rows=doctor_model.schedules(doctor_id))


@admin_bp.route("/doctors/<int:doctor_id>/schedule/<int:schedule_id>/delete",
                methods=["POST"])
@role_required("admin")
def delete_schedule(doctor_id, schedule_id):
    doctor_model.delete_schedule(doctor_id, schedule_id)
    flash("Time removed.", "success")
    return redirect(url_for("admin.schedule", doctor_id=doctor_id))


@admin_bp.route("/dashboard")
@role_required("admin")
def dashboard():
    statuses = report_model.status_counts()
    return render_template(
        "admin/dashboard.html", summary=report_model.summary(),
        report=report_model.doctor_report(),
        charts={
            "daily": report_model.daily_chart(),
            "monthly": report_model.monthly_chart(),
            "status": {"labels": [r["status"] for r in statuses],
                       "values": [int(r["total"]) for r in statuses]},
        })


@admin_bp.route("/patients")
@role_required("admin")
def patients():
    search = request.args.get("search", "").strip()[:100]
    return render_template("admin/patients.html", search=search,
                           patients=report_model.patients(search))


@admin_bp.route("/appointments")
@role_required("admin")
def appointments():
    status = request.args.get("status", "")
    if status not in STATUSES:
        status = ""
    try:
        day = date.fromisoformat(request.args.get("date", ""))
    except ValueError:
        day = None
    return render_template(
        "admin/appointments.html", statuses=STATUSES, status=status, day=day,
        rows=report_model.appointments(status, day))


@admin_bp.route("/appointments/<int:appointment_id>/cancel", methods=["POST"])
@role_required("admin")
def cancel_appointment(appointment_id):
    reason = request.form.get("reason", "").strip()[:255] or "Cancelled by admin"
    if report_model.cancel(appointment_id, g.user["user_id"], reason):
        flash("Appointment cancelled. The slot is free again.", "success")
    else:
        flash("This appointment cannot be cancelled.", "warning")
    return redirect(url_for("admin.appointments"))
