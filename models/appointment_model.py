"""Available slots, booking and cancellation."""
import secrets
from datetime import date, datetime, timedelta

from models.db import get_db

BOOKING_DAYS = 60          # patients can book up to this many days ahead


def _minutes(value):
    return int(value.total_seconds()) // 60


def clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _overlaps(start, length, booked):
    return any(start < _minutes(b["appointment_time"]) + b["slot_minutes"]
               and start + length > _minutes(b["appointment_time"])
               for b in booked)


def _free_slots(cursor, doctor_id, day):
    """Returns {start_minute: slot_length} for one doctor and date."""
    now = datetime.now()
    if not date.today() <= day <= date.today() + timedelta(days=BOOKING_DAYS):
        return {}
    cursor.execute(
        "SELECT start_time, end_time, slot_minutes FROM doctor_schedules "
        "WHERE doctor_id = %s AND day_of_week = %s", (doctor_id, day.weekday()))
    hours = cursor.fetchall()
    cursor.execute(
        "SELECT appointment_time, slot_minutes FROM appointments "
        "WHERE doctor_id = %s AND appointment_date = %s AND status <> 'Cancelled'",
        (doctor_id, day))
    booked = cursor.fetchall()
    free = {}
    for row in hours:
        length = row["slot_minutes"]
        start = _minutes(row["start_time"])
        while start + length <= _minutes(row["end_time"]):
            past = day == now.date() and start <= now.hour * 60 + now.minute
            if not past and not _overlaps(start, length, booked):
                free[start] = length
            start += length
    return dict(sorted(free.items()))


def free_slots(doctor_id, day):
    cursor = get_db().cursor(dictionary=True)
    slots = _free_slots(cursor, doctor_id, day)
    cursor.close()
    return [clock(m) for m in slots]


def book(patient_id, doctor_id, day, start, reason):
    """Returns the appointment ID shown to the user, or an error message."""
    conn = get_db()
    conn.commit()                       # start a fresh transaction
    cursor = conn.cursor(dictionary=True)
    try:
        # Lock the doctor, then the patient: other bookings for them must wait
        cursor.execute("SELECT consultation_fee FROM doctors WHERE doctor_id = %s FOR UPDATE",
                       (doctor_id,))
        fee = cursor.fetchall()[0]["consultation_fee"]
        cursor.execute("SELECT patient_id FROM patients WHERE patient_id = %s FOR UPDATE",
                       (patient_id,))
        cursor.fetchall()

        slots = _free_slots(cursor, doctor_id, day)
        if start not in slots:
            conn.rollback()
            return None, "That slot is no longer available."
        cursor.execute(
            "SELECT appointment_time, slot_minutes FROM appointments "
            "WHERE patient_id = %s AND appointment_date = %s AND status <> 'Cancelled'",
            (patient_id, day))
        if _overlaps(start, slots[start], cursor.fetchall()):
            conn.rollback()
            return None, "You already have an appointment at this time."

        code = f"APT-{day:%Y%m%d}-{secrets.token_hex(3).upper()}"
        cursor.execute(
            "INSERT INTO appointments (appointment_code, patient_id, doctor_id, "
            "appointment_date, appointment_time, slot_minutes, reason, consultation_fee) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (code, patient_id, doctor_id, day, clock(start), slots[start], reason, fee))
        conn.commit()
        return code, None
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()


def list_for_patient(patient_id):
    cursor = get_db().cursor(dictionary=True)
    cursor.execute(
        "SELECT a.appointment_id, a.appointment_code, a.appointment_date, "
        "a.appointment_time, a.status, a.consultation_fee, u.full_name AS doctor_name, "
        "d.specialization FROM appointments a "
        "JOIN doctors d ON d.doctor_id = a.doctor_id "
        "JOIN users u ON u.user_id = d.user_id "
        "WHERE a.patient_id = %s ORDER BY a.appointment_date, a.appointment_time",
        (patient_id,))
    rows = cursor.fetchall()
    cursor.close()
    now = datetime.now()
    for row in rows:
        row["time"] = clock(_minutes(row["appointment_time"]))
        when = datetime.combine(row["appointment_date"], datetime.min.time()) + row["appointment_time"]
        row["upcoming"] = row["status"] == "Confirmed" and when > now
    return rows


def cancel(appointment_id, patient_id, user_id):
    """Only the owner can cancel, and only a future confirmed appointment."""
    conn = get_db()
    conn.commit()
    cursor = conn.cursor()
    now = datetime.now()
    cursor.execute(
        "UPDATE appointments SET status = 'Cancelled', cancelled_at = %s, "
        "cancelled_by = %s, cancel_reason = 'Cancelled by patient' "
        "WHERE appointment_id = %s AND patient_id = %s AND status = 'Confirmed' "
        "AND (appointment_date > %s OR (appointment_date = %s AND appointment_time > %s))",
        (now.strftime("%Y-%m-%d %H:%M:%S"), user_id, appointment_id, patient_id,
         now.date(), now.date(), now.strftime("%H:%M:%S")))
    changed = cursor.rowcount == 1
    conn.commit()
    cursor.close()
    return changed
