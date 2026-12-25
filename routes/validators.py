"""Server-side input checks."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MOBILE_RE = re.compile(r"^[6-9]\d{9}$")     # Indian 10-digit mobile number
GENDERS = ("Male", "Female", "Other")


def password_error(password):
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password needs at least one letter and one number."
    return None


def personal_errors(data):
    """Checks shared by registration and profile update."""
    errors = []
    if not 2 <= len(data["full_name"]) <= 100:
        errors.append("Enter your full name.")
    if not MOBILE_RE.match(data["mobile"]):
        errors.append("Enter a valid 10-digit mobile number.")
    try:
        born = date.fromisoformat(data["date_of_birth"])
        if born > date.today() or born.year < date.today().year - 120:
            errors.append("Enter a real date of birth.")
    except ValueError:
        errors.append("Enter your date of birth.")
    if data["gender"] not in GENDERS:
        errors.append("Select a gender.")
    if not 5 <= len(data["address"]) <= 255:
        errors.append("Enter your address (5 to 255 characters).")
    return errors


def validate_registration(data, password, confirm):
    errors = personal_errors(data)
    if len(data["email"]) > 150 or not EMAIL_RE.match(data["email"]):
        errors.append("Enter a valid email address.")
    if password_error(password):
        errors.append(password_error(password))
    if password != confirm:
        errors.append("Passwords do not match.")
    return errors


def validate_doctor(data, password, is_new):
    errors = []
    if not 2 <= len(data["full_name"]) <= 100:
        errors.append("Enter the doctor's name.")
    if len(data["email"]) > 150 or not EMAIL_RE.match(data["email"]):
        errors.append("Enter a valid email address.")
    if not MOBILE_RE.match(data["mobile"]):
        errors.append("Enter a valid 10-digit mobile number.")
    if not 2 <= len(data["specialization"]) <= 100:
        errors.append("Enter the specialization.")
    if not 2 <= len(data["qualification"]) <= 150:
        errors.append("Enter the qualification.")
    try:
        if not 0 <= int(data["experience_years"]) <= 70:
            errors.append("Experience must be 0 to 70 years.")
    except ValueError:
        errors.append("Experience must be a whole number.")
    try:
        fee = Decimal(data["consultation_fee"])
        if not fee.is_finite() or not 0 <= fee <= 100000:
            errors.append("Fee must be between 0 and 100000.")
    except InvalidOperation:
        errors.append("Fee must be a number.")
    if (is_new or password) and password_error(password):
        errors.append(password_error(password))
    return errors
