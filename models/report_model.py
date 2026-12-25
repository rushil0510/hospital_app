"""Admin dashboard numbers, reports, patient list and appointment list."""
from datetime import date, datetime, timedelta

from models.db import get_db


def _query(sql, params=()):
    conn = get_db()
    conn.commit()                       # always read the latest data
    cursor = conn.cursor(dictionary=True)
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    cursor.close()
    return rows


def _count(sql, params=()):
    return int(_query(sql, params)[0]["total"])


def summary():
    today = date.today()
    return {
        "Registered patients": _count("SELECT COUNT(*) AS total FROM patients"),
        "Total doctors": _count("SELECT COUNT(*) AS total FROM doctors"),
        "Today's appointments": _count(
            "SELECT COUNT(*) AS total FROM appointments "
            "WHERE appointment_date = %s AND status <> 'Cancelled'", (today,)),
        "Upcoming (after today)": _count(
            "SELECT COUNT(*) AS total FROM appointments "
            "WHERE appointment_date > %s AND status = 'Confirmed'", (today,)),
        "Cancelled": _count(
            "SELECT COUNT(*) AS total FROM appointments WHERE status = 'Cancelled'"),
    }


def status_counts():
    return _query("SELECT status, COUNT(*) AS total FROM appointments "
                  "GROUP BY status ORDER BY status")


def doctor_report():
    """Revenue counts completed visits only."""
    return _query(
        "SELECT u.full_name, d.specialization, COUNT(a.appointment_id) AS total, "
        "COALESCE(SUM(CASE WHEN a.status = 'Completed' THEN 1 ELSE 0 END), 0) AS completed, "
        "COALESCE(SUM(CASE WHEN a.status = 'Cancelled' THEN 1 ELSE 0 END), 0) AS cancelled, "
        "COALESCE(SUM(CASE WHEN a.status = 'No-Show' THEN 1 ELSE 0 END), 0) AS no_show, "
        "COALESCE(SUM(CASE WHEN a.status = 'Completed' THEN a.consultation_fee ELSE 0 END), 0) AS revenue "
        "FROM doctors d JOIN users u ON u.user_id = d.user_id "
        "LEFT JOIN appointments a ON a.doctor_id = d.doctor_id "
        "GROUP BY d.doctor_id, u.full_name, d.specialization "
        "ORDER BY total DESC, u.full_name")


def _per_day(start, end):
    rows = _query(
        "SELECT appointment_date, COUNT(*) AS total FROM appointments "
        "WHERE appointment_date BETWEEN %s AND %s AND status <> 'Cancelled' "
        "GROUP BY appointment_date", (start, end))
    return {row["appointment_date"]: int(row["total"]) for row in rows}


def daily_chart():
    """A week back and a week ahead, including days with zero."""
    start = date.today() - timedelta(days=7)
    days = [start + timedelta(days=i) for i in range(15)]
    counts = _per_day(days[0], days[-1])
    return {"labels": [d.strftime("%d %b") for d in days],
            "values": [counts.get(d, 0) for d in days]}


def monthly_chart():
    """Five months back, this month and the next month."""
    this_month = date.today().year * 12 + date.today().month - 1
    months = [date(m // 12, m % 12 + 1, 1) for m in range(this_month - 5, this_month + 2)]
    after = this_month + 2
    end = date(after // 12, after % 12 + 1, 1) - timedelta(days=1)
    totals = {}
    for day, count in _per_day(months[0], end).items():
        key = (day.year, day.month)
        totals[key] = totals.get(key, 0) + count
    return {"labels": [m.strftime("%b %Y") for m in months],
            "values": [totals.get((m.year, m.month), 0) for m in months]}


def patients(search=""):
    """Password hashes are never selected."""
    safe = search.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    like = f"%{safe}%"
    return _query(
        "SELECT u.full_name, u.email, u.mobile, p.date_of_birth, p.gender, p.address, "
        "COUNT(a.appointment_id) AS total FROM patients p "
        "JOIN users u ON u.user_id = p.user_id "
        "LEFT JOIN appointments a ON a.patient_id = p.patient_id "
        "WHERE u.full_name LIKE %s ESCAPE '!' OR u.mobile LIKE %s ESCAPE '!' "
        "GROUP BY p.patient_id, u.full_name, u.email, u.mobile, p.date_of_birth, "
        "p.gender, p.address ORDER BY u.full_name", (like, like))


def appointments(status="", day=None):
    sql = (
        "SELECT a.appointment_id, a.appointment_code, a.appointment_date, "
        "a.appointment_time, a.status, a.cancelled_at, a.cancel_reason, "
        "pu.full_name AS patient_name, du.full_name AS doctor_name "
        "FROM appointments a "
        "JOIN patients p ON p.patient_id = a.patient_id "
        "JOIN users pu ON pu.user_id = p.user_id "
        "JOIN doctors d ON d.doctor_id = a.doctor_id "
        "JOIN users du ON du.user_id = d.user_id WHERE 1 = 1 ")
    params = []
    if status:
        sql += "AND a.status = %s "
        params.append(status)
    if day:
        sql += "AND a.appointment_date = %s "
        params.append(day)
    rows = _query(sql + "ORDER BY a.appointment_date DESC, a.appointment_time DESC",
                  tuple(params))
    for row in rows:
        minutes = int(row["appointment_time"].total_seconds()) // 60
        row["time"] = f"{minutes // 60:02d}:{minutes % 60:02d}"
        row["can_cancel"] = (row["status"] == "Confirmed"
                             and row["appointment_date"] >= date.today())
    return rows


def cancel(appointment_id, admin_user_id, reason):
    conn = get_db()
    conn.commit()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE appointments SET status = 'Cancelled', cancelled_at = %s, "
        "cancelled_by = %s, cancel_reason = %s "
        "WHERE appointment_id = %s AND status = 'Confirmed' AND appointment_date >= %s",
        (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), admin_user_id, reason,
         appointment_id, date.today()))
    changed = cursor.rowcount == 1
    conn.commit()
    cursor.close()
    return changed
