"""Two patients try to book the SAME slot at the same moment.
Run:  venv\\Scripts\\python.exe concurrency_test.py
Needs: MySQL running, a doctor with working hours, and two patients."""
import threading
from datetime import date, timedelta

from app import app
from models import appointment_model
from models.db import get_db


def find_slot(cursor):
    cursor.execute("SELECT d.doctor_id FROM doctors d JOIN users u "
                   "ON u.user_id = d.user_id WHERE u.is_active = 1")
    for (doctor_id,) in cursor.fetchall():
        for ahead in range(1, 31):
            day = date.today() + timedelta(days=ahead)
            free = appointment_model.free_slots(doctor_id, day)
            if free:
                hour, minute = map(int, free[0].split(":"))
                return doctor_id, day, hour * 60 + minute
    return None


with app.app_context():
    cursor = get_db().cursor()
    cursor.execute("SELECT patient_id FROM patients LIMIT 2")
    patients = [row[0] for row in cursor.fetchall()]
    slot = find_slot(cursor)

if len(patients) < 2 or slot is None:
    raise SystemExit("Need two registered patients and a doctor with free slots.")

barrier = threading.Barrier(2)
results = []


def attempt(patient_id):
    with app.app_context():
        barrier.wait()                       # both start together
        try:
            results.append(appointment_model.book(patient_id, *slot, "concurrency test"))
        except Exception as error:
            results.append((None, f"Database refused: {error}"))


threads = [threading.Thread(target=attempt, args=(p,)) for p in patients]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()

for code, error in results:
    print(code or error)
codes = [code for code, _ in results if code]
print("PASS: only one booking succeeded" if len(codes) == 1 else "FAIL: check the output")

with app.app_context():                      # remove the test booking
    conn = get_db()
    cursor = conn.cursor()
    for code in codes:
        cursor.execute("DELETE FROM appointments WHERE appointment_code = %s", (code,))
    conn.commit()
