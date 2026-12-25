# CityCare: Hospital Appointment Management System

A database-driven web application for small hospitals and clinics.
Python (Flask), MySQL or MariaDB, Bootstrap 5, Chart.js. All data is fictional.

## Features
- **Patient:** register, login, profile, search doctors, book and cancel, visit history
- **Doctor:** own schedule, patient details, status updates, visit notes
- **Admin:** doctors and schedules, patients, appointments, dashboard, charts, reports

## Setup (Windows with XAMPP)
1. Start **MySQL** in the XAMPP Control Panel.
2. In this folder, open Command Prompt and run:

       C:\xampp\mysql\bin\mysql.exe -u root < database_xampp.sql
       python -m venv venv
       venv\Scripts\python.exe -m pip install -r requirements.txt
       copy .env.example .env

   Edit `.env` and set a long random `SECRET_KEY`. Keep an existing `.env`.
3. `venv\Scripts\python.exe create_admin.py`
4. `venv\Scripts\python.exe app.py`, then open http://127.0.0.1:5000

For MySQL Server use `database.sql` and a database user with only
SELECT, INSERT, UPDATE and DELETE rights.

## Structure
`routes/` pages and permissions, `models/` all SQL, `templates/` HTML,
`static/` CSS and JavaScript, `reports.sql` analysis queries.

## Security
Hashed passwords, role checks, ownership checks, CSRF tokens, parameterised
SQL, server-side validation, HttpOnly session cookies with 30 minute timeout.

## Test checklist
| # | Test | Expected |
|---|---|---|
| 1 | Register, then login as patient | Patient dashboard |
| 2 | Register the same email again | Error, no second account |
| 3 | Doctor login and admin login | Each sees own dashboard |
| 4 | Open a doctor profile | Weekly availability shown |
| 5 | Book a free slot | Appointment ID shown |
| 6 | Open the same date again | Booked slot is missing |
| 7 | Cancel the booking | Status Cancelled |
| 8 | Book the same slot again | Success |
| 9 | Doctor saves notes | Appears in patient visit history |
| 10 | Patient opens /admin/dashboard | Access denied |
| 11 | Run `concurrency_test.py` | Only one booking succeeds |

## Known limitations
Not production ready: no login attempt limit, no password reset, no email or
SMS reminders, no HTTPS setup, and it runs on Flask's development server.
