"""Run once to create the admin account:  python create_admin.py"""
import getpass

import mysql.connector
from werkzeug.security import generate_password_hash

from app import app
from models import user_model
from routes.validators import EMAIL_RE, MOBILE_RE, password_error

name = input("Admin name: ").strip()
email = input("Admin email: ").strip().lower()
mobile = input("Admin mobile (10 digits): ").strip()
password = getpass.getpass("Password (hidden while typing): ")

if not name or not EMAIL_RE.match(email) or not MOBILE_RE.match(mobile):
    print("Invalid name, email or mobile. Run the script again.")
elif password_error(password):
    print(password_error(password))
else:
    with app.app_context():
        try:
            user_model.create_admin(name, email, mobile,
                                    generate_password_hash(password))
            print("Admin created. You can now log in.")
        except mysql.connector.IntegrityError:
            print("That email or mobile is already registered.")
