-- Hospital Appointment Management System
-- Requires MySQL 8.0.16 or newer (recommended: 8.4 LTS)
-- Safe to run more than once: existing tables are left untouched.

CREATE DATABASE IF NOT EXISTS hospital_db
    CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

USE hospital_db;

-- 1. Login accounts for all three roles
CREATE TABLE IF NOT EXISTS users (
    user_id        INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    full_name      VARCHAR(100) NOT NULL,
    email          VARCHAR(150) NOT NULL,
    mobile         VARCHAR(15)  NOT NULL,
    password_hash  VARCHAR(255) NOT NULL,
    role           ENUM('admin', 'doctor', 'patient') NOT NULL,
    is_active      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_users_email  UNIQUE (email),
    CONSTRAINT uq_users_mobile UNIQUE (mobile),
    INDEX idx_users_name (full_name)
) ENGINE=InnoDB;

-- 2. Extra details for patients (one-to-one with users)
CREATE TABLE IF NOT EXISTS patients (
    patient_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id        INT UNSIGNED NOT NULL,
    date_of_birth  DATE NOT NULL,
    gender         ENUM('Male', 'Female', 'Other') NOT NULL,
    address        VARCHAR(255) NOT NULL,
    CONSTRAINT uq_patients_user UNIQUE (user_id),
    CONSTRAINT fk_patients_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- 3. Extra details for doctors (one-to-one with users)
CREATE TABLE IF NOT EXISTS doctors (
    doctor_id         INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id           INT UNSIGNED NOT NULL,
    specialization    VARCHAR(100) NOT NULL,
    qualification     VARCHAR(150) NOT NULL,
    experience_years  TINYINT UNSIGNED NOT NULL,
    consultation_fee  DECIMAL(8,2) NOT NULL,
    CONSTRAINT uq_doctors_user UNIQUE (user_id),
    CONSTRAINT fk_doctors_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE RESTRICT,
    CONSTRAINT chk_doctors_fee CHECK (consultation_fee >= 0),
    INDEX idx_doctors_specialization (specialization)
) ENGINE=InnoDB;

-- 4. Weekly working hours. Time slots are calculated from these rows.
CREATE TABLE IF NOT EXISTS doctor_schedules (
    schedule_id   INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    doctor_id     INT UNSIGNED NOT NULL,
    day_of_week   TINYINT UNSIGNED NOT NULL,          -- 0 = Monday ... 6 = Sunday
    start_time    TIME NOT NULL,
    end_time      TIME NOT NULL,
    slot_minutes  SMALLINT UNSIGNED NOT NULL DEFAULT 30,
    CONSTRAINT uq_schedule UNIQUE (doctor_id, day_of_week, start_time),
    CONSTRAINT fk_schedule_doctor FOREIGN KEY (doctor_id)
        REFERENCES doctors (doctor_id) ON DELETE CASCADE,
    CONSTRAINT chk_schedule_day   CHECK (day_of_week BETWEEN 0 AND 6),
    CONSTRAINT chk_schedule_time  CHECK (end_time > start_time),
    CONSTRAINT chk_schedule_slot  CHECK (slot_minutes BETWEEN 5 AND 240)
) ENGINE=InnoDB;

-- 5. Appointments, including cancellation history
CREATE TABLE IF NOT EXISTS appointments (
    appointment_id    INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    appointment_code  VARCHAR(20) NOT NULL,           -- shown to users
    patient_id        INT UNSIGNED NOT NULL,
    doctor_id         INT UNSIGNED NOT NULL,
    appointment_date  DATE NOT NULL,
    appointment_time  TIME NOT NULL,
    slot_minutes      SMALLINT UNSIGNED NOT NULL,     -- length at time of booking
    status            ENUM('Confirmed', 'Completed', 'Cancelled', 'No-Show')
                      NOT NULL DEFAULT 'Confirmed',
    reason            VARCHAR(255),
    consultation_fee  DECIMAL(8,2) NOT NULL,          -- fee at time of booking
    cancelled_at      DATETIME NULL,
    cancelled_by      INT UNSIGNED NULL,
    cancel_reason     VARCHAR(255) NULL,
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                      ON UPDATE CURRENT_TIMESTAMP,
    -- 1 while the slot is taken, NULL once cancelled.
    -- A UNIQUE index ignores rows containing NULL, so cancelled slots are free.
    active_slot       TINYINT GENERATED ALWAYS AS
                      (CASE WHEN status = 'Cancelled' THEN NULL ELSE 1 END) STORED,
    CONSTRAINT uq_appointment_code UNIQUE (appointment_code),
    CONSTRAINT uq_doctor_slot
        UNIQUE (doctor_id, appointment_date, appointment_time, active_slot),
    CONSTRAINT uq_patient_slot
        UNIQUE (patient_id, appointment_date, appointment_time, active_slot),
    CONSTRAINT fk_appt_patient FOREIGN KEY (patient_id)
        REFERENCES patients (patient_id) ON DELETE RESTRICT,
    CONSTRAINT fk_appt_doctor FOREIGN KEY (doctor_id)
        REFERENCES doctors (doctor_id) ON DELETE RESTRICT,
    CONSTRAINT fk_appt_cancelled_by FOREIGN KEY (cancelled_by)
        REFERENCES users (user_id) ON DELETE RESTRICT,
    INDEX idx_appt_date_status (appointment_date, status),
    INDEX idx_appt_status (status)
) ENGINE=InnoDB;

-- 6. Consultation notes (at most one per appointment)
CREATE TABLE IF NOT EXISTS visit_records (
    visit_id        INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    appointment_id  INT UNSIGNED NOT NULL,
    diagnosis       VARCHAR(255),
    notes           TEXT NOT NULL,
    prescription    TEXT,
    follow_up_date  DATE,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                    ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_visit_appointment UNIQUE (appointment_id),
    CONSTRAINT fk_visit_appointment FOREIGN KEY (appointment_id)
        REFERENCES appointments (appointment_id) ON DELETE RESTRICT
) ENGINE=InnoDB;
