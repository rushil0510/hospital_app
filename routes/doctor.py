"""Doctor pages and the patient's visit history."""
from datetime import date

from flask import (Blueprint, abort, flash, g, redirect, render_template,
                   request, url_for)

from models import doctor_model, patient_model, visit_model
from routes.admin import DAYS
from routes.decorators import role_required

doctor_bp = Blueprint("doctor", __name__)


def my_doctor_id():
    doctor_id = visit_model.doctor_id_for(g.user["user_id"])
    if doctor_id is None:
        abort(404)
    return doctor_id


def my_appointment(appointment_id):
    """404 unless this appointment belongs to the logged-in doctor."""
    appointment = visit_model.get_for_doctor(appointment_id, my_doctor_id())
    if appointment is None:
        abort(404)
    return appointment


@doctor_bp.route("/doctor/appointments")
@role_required("doctor")
def appointments():
    doctor_id = my_doctor_id()
    rows = visit_model.list_for_doctor(doctor_id)
    today = date.today()
    active = [r for r in rows if r["status"] != "Cancelled"]
    return render_template(
        "doctor/appointments.html", days=DAYS,
        hours=doctor_model.schedules(doctor_id),
        sections=[
            ("Today", [r for r in active if r["appointment_date"] == today]),
            ("Upcoming", [r for r in active if r["appointment_date"] > today]),
            ("Past and cancelled", [r for r in rows if r["appointment_date"] < today
                                    or r["status"] == "Cancelled"][::-1])])


@doctor_bp.route("/doctor/appointments/<int:appointment_id>")
@role_required("doctor")
def detail(appointment_id):
    a = my_appointment(appointment_id)
    history = visit_model.history_with_doctor(a["patient_id"], my_doctor_id())
    return render_template(
        "doctor/detail.html", a=a,
        history=[h for h in history if h["appointment_id"] != appointment_id],
        started=a["appointment_date"] <= date.today(),
        not_past=a["appointment_date"] >= date.today())


@doctor_bp.route("/doctor/appointments/<int:appointment_id>/status", methods=["POST"])
@role_required("doctor")
def status(appointment_id):
    a = my_appointment(appointment_id)
    if visit_model.set_status(a, request.form.get("status"), g.user["user_id"]):
        flash("Status updated.", "success")
    else:
        flash("That status change is not allowed.", "warning")
    return redirect(url_for("doctor.detail", appointment_id=appointment_id))


@doctor_bp.route("/doctor/appointments/<int:appointment_id>/notes", methods=["POST"])
@role_required("doctor")
def notes(appointment_id):
    a = my_appointment(appointment_id)
    data = {name: request.form.get(name, "").strip() for name in
            ("diagnosis", "notes", "prescription", "follow_up_date")}
    error = None
    if a["appointment_date"] > date.today():
        error = "Notes can be added on or after the appointment date."
    elif not data["notes"] or len(data["notes"]) > 5000 \
            or len(data["prescription"]) > 5000 or len(data["diagnosis"]) > 255:
        error = "Enter visit notes (keep the text within the limits)."
    elif data["follow_up_date"]:
        try:
            if date.fromisoformat(data["follow_up_date"]) < a["appointment_date"]:
                error = "Follow-up date cannot be before the visit."
        except ValueError:
            error = "Enter a valid follow-up date."
    if error:
        flash(error, "danger")
    elif visit_model.save_notes(appointment_id, data):
        flash("Visit notes saved.", "success")
    else:
        flash("Notes cannot be added to this appointment.", "warning")
    return redirect(url_for("doctor.detail", appointment_id=appointment_id))


@doctor_bp.route("/visits")
@role_required("patient")
def visits():
    patient_id = patient_model.patient_id_for(g.user["user_id"])
    return render_template("doctor/visits.html",
                           visits=visit_model.patient_history(patient_id))
