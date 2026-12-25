"""All SQL about a patient's own profile."""
from models.db import get_db


def get_by_user(user_id):
    cursor = get_db().cursor(dictionary=True)
    cursor.execute(
        "SELECT u.full_name, u.email, u.mobile, p.date_of_birth, p.gender, p.address "
        "FROM patients p JOIN users u ON u.user_id = p.user_id "
        "WHERE p.user_id = %s", (user_id,))
    rows = cursor.fetchall()
    cursor.close()
    return rows[0] if rows else None


def update(user_id, data):
    conn = get_db()
    conn.commit()                      # close any earlier read
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE users SET full_name = %s, mobile = %s WHERE user_id = %s",
                       (data["full_name"], data["mobile"], user_id))
        cursor.execute(
            "UPDATE patients SET date_of_birth = %s, gender = %s, address = %s "
            "WHERE user_id = %s",
            (data["date_of_birth"], data["gender"], data["address"], user_id))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()


def patient_id_for(user_id):
    cursor = get_db().cursor(dictionary=True)
    cursor.execute("SELECT patient_id FROM patients WHERE user_id = %s", (user_id,))
    rows = cursor.fetchall()
    cursor.close()
    return rows[0]["patient_id"] if rows else None
