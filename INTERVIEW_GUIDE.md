# Interview guide

## 30 second introduction
"I built a hospital appointment system with Flask and MySQL. It has three roles:
admin, doctor and patient. The main challenge was preventing double booking, and
the admin dashboard reports on live database data."

## Questions and answers
**How do you prevent double booking?**
The booking runs in a transaction that locks the doctor row, rechecks free slots
and then inserts. A UNIQUE key is the final safety net.

**Why active_slot?** A cancelled row must stay as history but free the slot.
The column becomes NULL, and UNIQUE indexes allow repeated NULLs.

**How is it normalised?** Login details are only in users. Patient and doctor
details are in their own tables. Slots are calculated, not stored.

**Why is the fee stored in appointments?** It is the price at the time of
booking, so later changes do not alter past revenue.

**How do you stop SQL injection?** Values are passed separately with %s
placeholders.

**How are passwords stored?** As salted hashes made by Werkzeug.

**Difference between authentication and authorization?** Login proves who you
are. Role and ownership checks decide what you may open.

**LEFT JOIN or JOIN in the doctor report?** LEFT JOIN, so doctors with no
appointments still appear.

**What would you improve?** Login rate limiting, reminders, deployment with
HTTPS, automated tests.

## Before the interview
- Run every query in `reports.sql` and explain each line in your own words.
- Read `models/appointment_model.py` until you can explain `book()`.
- Be honest that you used AI help, and say which parts you tested and understood.
