"""All SQL about doctors and their weekly schedules."""
from models.db import get_db

SELECT_DOCTOR = (
    "SELECT d.doctor_id, d.user_id, d.specialization, d.qualification, "
    "d.experience_years, d.consultation_fee, u.full_name, u.email, u.mobile, "
    "u.is_active FROM doctors d JOIN users u ON u.user_id = d.user_id ")


def _query(sql, params=()):
    cursor = get_db().cursor(dictionary=True)
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    cursor.close()
    return rows


def _transaction(work):
    """Run several statements together: all are saved, or none."""
    conn = get_db()
    conn.commit()                      # close any earlier read
    cursor = conn.cursor(dictionary=True)
    try:
        result = work(cursor)
        conn.commit()
        return result
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()


def list_all():
    return _query(SELECT_DOCTOR + "ORDER BY u.full_name")


def search(name="", specialization=""):
    """Active doctors only, filtered by part of a name and/or specialization."""
    sql = SELECT_DOCTOR + "WHERE u.is_active = 1 "
    params = []
    if name:
        safe = name.replace("!", "!!").replace("%", "!%").replace("_", "!_")
        sql += "AND u.full_name LIKE %s ESCAPE '!' "
        params.append(f"%{safe}%")
    if specialization:
        sql += "AND d.specialization = %s "
        params.append(specialization)
    return _query(sql + "ORDER BY u.full_name", tuple(params))


def specializations():
    rows = _query(
        "SELECT DISTINCT d.specialization FROM doctors d "
        "JOIN users u ON u.user_id = d.user_id WHERE u.is_active = 1 "
        "ORDER BY d.specialization")
    return [row["specialization"] for row in rows]


def get(doctor_id):
    rows = _query(SELECT_DOCTOR + "WHERE d.doctor_id = %s", (doctor_id,))
    return rows[0] if rows else None


def create(data, password_hash):
    def work(cursor):
        cursor.execute(
            "INSERT INTO users (full_name, email, mobile, password_hash, role) "
            "VALUES (%s, %s, %s, %s, 'doctor')",
            (data["full_name"], data["email"], data["mobile"], password_hash))
        cursor.execute(
            "INSERT INTO doctors (user_id, specialization, qualification, "
            "experience_years, consultation_fee) VALUES (%s, %s, %s, %s, %s)",
            (cursor.lastrowid, data["specialization"], data["qualification"],
             data["experience_years"], data["consultation_fee"]))
    _transaction(work)


def update(doctor, data, password_hash=None):
    def work(cursor):
        cursor.execute(
            "UPDATE users SET full_name = %s, email = %s, mobile = %s "
            "WHERE user_id = %s",
            (data["full_name"], data["email"], data["mobile"], doctor["user_id"]))
        if password_hash:
            cursor.execute("UPDATE users SET password_hash = %s WHERE user_id = %s",
                           (password_hash, doctor["user_id"]))
        cursor.execute(
            "UPDATE doctors SET specialization = %s, qualification = %s, "
            "experience_years = %s, consultation_fee = %s WHERE doctor_id = %s",
            (data["specialization"], data["qualification"],
             data["experience_years"], data["consultation_fee"],
             doctor["doctor_id"]))
    _transaction(work)


def set_active(user_id, active):
    _transaction(lambda cursor: cursor.execute(
        "UPDATE users SET is_active = %s WHERE user_id = %s", (active, user_id)))


def delete(doctor):
    """MySQL refuses this if the doctor has any appointment."""
    def work(cursor):
        cursor.execute("DELETE FROM doctors WHERE doctor_id = %s",
                       (doctor["doctor_id"],))      # schedules are removed too
        cursor.execute("DELETE FROM users WHERE user_id = %s", (doctor["user_id"],))
    _transaction(work)


def _minutes(value):
    """MySQL returns TIME as a duration; turn it into minutes after midnight."""
    return int(value.total_seconds()) // 60


def _clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def schedules(doctor_id):
    rows = _query(
        "SELECT * FROM doctor_schedules WHERE doctor_id = %s "
        "ORDER BY day_of_week, start_time", (doctor_id,))
    for row in rows:
        row["start"] = _clock(_minutes(row["start_time"]))
        row["end"] = _clock(_minutes(row["end_time"]))
    return rows


def add_schedule(doctor_id, days, start, end, slot_minutes):
    """start and end are minutes after midnight. Returns days that clashed."""
    def work(cursor):
        # Lock this doctor so two admins cannot add clashing hours together
        cursor.execute("SELECT doctor_id FROM doctors WHERE doctor_id = %s FOR UPDATE",
                       (doctor_id,))
        cursor.fetchall()
        clashes = []
        for day in days:
            cursor.execute(
                "SELECT start_time, end_time FROM doctor_schedules "
                "WHERE doctor_id = %s AND day_of_week = %s", (doctor_id, day))
            if any(start < _minutes(r["end_time"]) and end > _minutes(r["start_time"])
                   for r in cursor.fetchall()):
                clashes.append(day)
                continue
            cursor.execute(
                "INSERT INTO doctor_schedules (doctor_id, day_of_week, start_time, "
                "end_time, slot_minutes) VALUES (%s, %s, %s, %s, %s)",
                (doctor_id, day, _clock(start), _clock(end), slot_minutes))
        return clashes
    return _transaction(work)


def delete_schedule(doctor_id, schedule_id):
    _transaction(lambda cursor: cursor.execute(
        "DELETE FROM doctor_schedules WHERE schedule_id = %s AND doctor_id = %s",
        (schedule_id, doctor_id)))
