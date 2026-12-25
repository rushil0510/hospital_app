"""All SQL about user accounts. %s placeholders prevent SQL injection."""
from models.db import get_db


def _fetch_one(sql, params):
    cursor = get_db().cursor(dictionary=True)
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    cursor.close()
    return rows[0] if rows else None


def find_by_email(email):
    return _fetch_one("SELECT * FROM users WHERE email = %s", (email,))


def find_by_id(user_id):
    return _fetch_one(
        "SELECT user_id, full_name, email, role, is_active FROM users WHERE user_id = %s",
        (user_id,))


def _insert_user(cursor, full_name, email, mobile, password_hash, role):
    cursor.execute(
        "INSERT INTO users (full_name, email, mobile, password_hash, role) "
        "VALUES (%s, %s, %s, %s, %s)",
        (full_name, email, mobile, password_hash, role))
    return cursor.lastrowid


def create_patient(data, password_hash):
    """Save both rows together: if one fails, neither is kept."""
    conn = get_db()
    cursor = conn.cursor()
    try:
        user_id = _insert_user(cursor, data["full_name"], data["email"],
                               data["mobile"], password_hash, "patient")
        cursor.execute(
            "INSERT INTO patients (user_id, date_of_birth, gender, address) "
            "VALUES (%s, %s, %s, %s)",
            (user_id, data["date_of_birth"], data["gender"], data["address"]))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()


def create_admin(full_name, email, mobile, password_hash):
    conn = get_db()
    cursor = conn.cursor()
    _insert_user(cursor, full_name, email, mobile, password_hash, "admin")
    conn.commit()
    cursor.close()
