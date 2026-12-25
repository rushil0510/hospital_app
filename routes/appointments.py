"""Booking, available slots, My Appointments and cancellation."""
from datetime import date, time, timedelta

import mysql.connector
from flask import (Blueprint, abort, flash, g, jsonify, redirect,
                   render_template, request, url_for)

from models import appointment_model, doctor_model, patient_model
from routes.decorators import role_required

appointments_bp = Blueprint("appointments", __name__)


def active_doctor(doctor_id):
    doctor = doctor_model.get(doctor_id)
    if doctor is None or not doctor["is_active"]:
        abort(404)
    return doctor


@appointments_bp.route("/doctors/<int:doctor_id>/slots")
@role_required("patient")
def slots(doctor_id):
    active_doctor(doctor_id)
    try:
        day = date.fromisoformat(request.args.get("date", ""))
    except ValueError:
        return jsonify(slots=[])
    return jsonify(slots=appointment_model.free_slots(doctor_id, day))


@appointments_bp.route("/doctors/<int:doctor_id>/book", methods=["GET", "POST"])
@role_required("patient")
def book(doctor_id):
    doctor = active_doctor(doctor_id)
    if request.method == "POST":
        try:
            day = date.fromisoformat(request.form.get("date", ""))
            start = time.fromisoformat(request.form.get("slot", ""))
        except ValueError:
            flash("Choose a date and a time slot.", "danger")
            return redirect(url_for("appointments.book", doctor_id=doctor_id))
        try:
            code, error = appointment_model.book(
                patient_model.patient_id_for(g.user["user_id"]), doctor_id, day,
                start.hour * 60 + start.minute,
                request.form.get("reason", "").strip()[:255])
        except mysql.connector.IntegrityError as problem:
            if problem.errno != 1062:
                raise
            code, error = None, "That slot is no longer available."
        if error:
            flash(error, "danger")
            return redirect(url_for("appointments.book", doctor_id=doctor_id))
        flash(f"Appointment booked. Your appointment ID is {code}.", "success")
        return redirect(url_for("appointments.mine"))
    today = date.today()
    return render_template(
        "appointments/book.html", doctor=doctor, today=today.isoformat(),
        last=(today + timedelta(days=appointment_model.BOOKING_DAYS)).isoformat())


@appointments_bp.route("/appointments")
@role_required("patient")
def mine():
    rows = appointment_model.list_for_patient(
        patient_model.patient_id_for(g.user["user_id"]))
    return render_template(
        "appointments/mine.html",
        upcoming=[r for r in rows if r["upcoming"]],
        history=[r for r in rows if not r["upcoming"]][::-1])


@appointments_bp.route("/appointments/<int:appointment_id>/cancel", methods=["POST"])
@role_required("patient")
def cancel(appointment_id):
    if appointment_model.cancel(appointment_id,
                                patient_model.patient_id_for(g.user["user_id"]),
                                g.user["user_id"]):
        flash("Appointment cancelled. The slot is free again.", "success")
    else:
        flash("This appointment cannot be cancelled.", "warning")
    return redirect(url_for("appointments.mine"))
