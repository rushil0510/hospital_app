"""Start the website with:  python app.py"""
import os

import mysql.connector
from flask import Flask, render_template, session
from flask_wtf import CSRFProtect

from config import Config
from models import db
from routes.admin import admin_bp
from routes.appointments import appointments_bp
from routes.auth import auth_bp
from routes.doctor import doctor_bp
from routes.main import main_bp
from routes.patient import patient_bp

app = Flask(__name__)
app.config.from_object(Config)
CSRFProtect(app)          # protects every form
db.init_app(app)

app.register_blueprint(main_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(patient_bp)
app.register_blueprint(appointments_bp)
app.register_blueprint(doctor_bp)


@app.after_request
def private_pages(response):
    """Do not let the browser keep copies of pages seen while logged in."""
    if "user_id" in session:
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.errorhandler(403)
def forbidden(error):
    return render_template("error.html", title="Access denied",
                           message="You are not allowed to open this page."), 403


@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", title="Page not found",
                           message="This page does not exist."), 404


@app.errorhandler(mysql.connector.Error)
def database_error(error):
    app.logger.error("Database error: %s", error)   # details appear in the terminal
    return render_template("error.html", title="Database problem",
                           message="Could not use the database. Check that MySQL "
                                   "is running in XAMPP, then see the terminal."), 500


if __name__ == "__main__":
    # Debug mode is off unless you add FLASK_DEBUG=1 to .env (own computer only)
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
