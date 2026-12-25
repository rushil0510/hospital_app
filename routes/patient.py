"""Doctor listing, doctor profile and the patient's own profile."""
import mysql.connector
from flask import (Blueprint, abort, flash, g, redirect, render_template,
                   request, url_for)

from models import doctor_model, patient_model
from routes.admin import DAYS
from routes.decorators import role_required
from routes.validators import personal_errors

patient_bp = Blueprint("patient", __name__)

FIELDS = ("full_name", "mobile", "date_of_birth", "gender", "address")


@patient_bp.route("/doctors")
def doctors():
    name = request.args.get("name", "").strip()[:100]
    specialization = request.args.get("specialization", "")
    return render_template(
        "patient/doctors.html", name=name, specialization=specialization,
        specializations=doctor_model.specializations(),
        doctors=doctor_model.search(name, specialization))


@patient_bp.route("/doctors/<int:doctor_id>")
def doctor_profile(doctor_id):
    doctor = doctor_model.get(doctor_id)
    if doctor is None or not doctor["is_active"]:
        abort(404)
    return render_template("patient/doctor_profile.html", doctor=doctor, days=DAYS,
                           rows=doctor_model.schedules(doctor_id))


@patient_bp.route("/profile", methods=["GET", "POST"])
@role_required("patient")
def profile():
    # The user id comes from the session, so nobody can edit another patient
    patient = patient_model.get_by_user(g.user["user_id"])
    if patient is None:
        abort(404)
    form = patient
    if request.method == "POST":
        form = {name: request.form.get(name, "").strip() for name in FIELDS}
        form["email"] = patient["email"]
        errors = personal_errors(form)
        if not errors:
            try:
                patient_model.update(g.user["user_id"], form)
                flash("Profile updated.", "success")
                return redirect(url_for("patient.profile"))
            except mysql.connector.IntegrityError as error:
                if error.errno != 1062:
                    raise
                errors = ["This mobile number is already used."]
        for message in errors:
            flash(message, "danger")
    return render_template("patient/profile.html", form=form)
