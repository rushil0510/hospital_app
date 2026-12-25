"""Doctor's appointments, status updates, visit notes and history."""
from datetime import date, datetime

from models.db import get_db


def _query(sql, params):
    cursor = get_db().cursor(dictionary=True)
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    cursor.close()
    for row in rows:
        if "appointment_time" in row:
            minutes = int(row["appointment_time"].total_seconds()) // 60
            row["time"] = f"{minutes // 60:02d}:{minutes % 60:02d}"
    return rows


def doctor_id_for(user_id):
    rows = _query("SELECT doctor_id FROM doctors WHERE user_id = %s", (user_id,))
    return rows[0]["doctor_id"] if rows else None


DOCTOR_VIEW = (
    "SELECT a.appointment_id, a.appointment_code, a.appointment_date, "
    "a.appointment_time, a.status, a.reason, a.patient_id, "
    "u.full_name AS patient_name, u.mobile, u.email, p.date_of_birth, p.gender, "
    "p.address, v.diagnosis, v.notes, v.prescription, v.follow_up_date "
    "FROM appointments a JOIN patients p ON p.patient_id = a.patient_id "
    "JOIN users u ON u.user_id = p.user_id "
    "LEFT JOIN visit_records v ON v.appointment_id = a.appointment_id ")


def list_for_doctor(doctor_id):
    return _query(DOCTOR_VIEW + "WHERE a.doctor_id = %s "
                  "ORDER BY a.appointment_date, a.appointment_time", (doctor_id,))


def get_for_doctor(appointment_id, doctor_id):
    """None if the appointment belongs to another doctor."""
    rows = _query(DOCTOR_VIEW + "WHERE a.appointment_id = %s AND a.doctor_id = %s",
                  (appointment_id, doctor_id))
    return rows[0] if rows else None


def history_with_doctor(patient_id, doctor_id):
    return _query(DOCTOR_VIEW + "WHERE a.patient_id = %s AND a.doctor_id = %s "
                  "ORDER BY a.appointment_date DESC, a.appointment_time DESC",
                  (patient_id, doctor_id))


def patient_history(patient_id):
    """Past visits for the patient. Private doctor notes are not selected."""
    return _query(
        "SELECT a.appointment_code, a.appointment_date, a.appointment_time, a.status, "
        "u.full_name AS doctor_name, d.specialization, d.qualification, "
        "v.diagnosis, v.prescription, v.follow_up_date "
        "FROM appointments a JOIN doctors d ON d.doctor_id = a.doctor_id "
        "JOIN users u ON u.user_id = d.user_id "
        "LEFT JOIN visit_records v ON v.appointment_id = a.appointment_id "
        "WHERE a.patient_id = %s AND (a.appointment_date < %s OR a.status <> 'Confirmed') "
        "ORDER BY a.appointment_date DESC, a.appointment_time DESC",
        (patient_id, date.today()))


def set_status(appointment, status, user_id):
    """Only a Confirmed appointment can change. Returns True on success."""
    today = date.today()
    if status in ("Completed", "No-Show"):
        allowed = appointment["appointment_date"] <= today
    else:
        allowed = status == "Cancelled" and appointment["appointment_date"] >= today
    if not allowed:
        return False
    conn = get_db()
    conn.commit()
    cursor = conn.cursor()
    if status == "Cancelled":
        cursor.execute(
            "UPDATE appointments SET status = 'Cancelled', cancelled_at = %s, "
            "cancelled_by = %s, cancel_reason = 'Cancelled by doctor' "
            "WHERE appointment_id = %s AND status = 'Confirmed'",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), user_id,
             appointment["appointment_id"]))
    else:
        cursor.execute(
            "UPDATE appointments SET status = %s "
            "WHERE appointment_id = %s AND status = 'Confirmed'",
            (status, appointment["appointment_id"]))
    changed = cursor.rowcount == 1
    conn.commit()
    cursor.close()
    return changed


def save_notes(appointment_id, data):
    """Save the notes and mark the visit Completed, in one transaction."""
    conn = get_db()
    conn.commit()
    cursor = conn.cursor(dictionary=True)
    values = (data["diagnosis"], data["notes"], data["prescription"],
              data["follow_up_date"] or None, appointment_id)
    try:
        cursor.execute("SELECT status FROM appointments WHERE appointment_id = %s "
                       "FOR UPDATE", (appointment_id,))
        if cursor.fetchall()[0]["status"] not in ("Confirmed", "Completed"):
            conn.rollback()
            return False
        cursor.execute("SELECT visit_id FROM visit_records WHERE appointment_id = %s",
                       (appointment_id,))
        if cursor.fetchall():
            cursor.execute(
                "UPDATE visit_records SET diagnosis = %s, notes = %s, prescription = %s, "
                "follow_up_date = %s WHERE appointment_id = %s", values)
        else:
            cursor.execute(
                "INSERT INTO visit_records (diagnosis, notes, prescription, "
                "follow_up_date, appointment_id) VALUES (%s, %s, %s, %s, %s)", values)
        cursor.execute("UPDATE appointments SET status = 'Completed' "
                       "WHERE appointment_id = %s", (appointment_id,))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
