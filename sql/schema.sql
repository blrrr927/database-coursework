-- COMP4128 coursework: Campus Facility Booking and Approval System
-- Run this script first on an empty MariaDB server.

CREATE DATABASE IF NOT EXISTS campus_booking
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE campus_booking;
SET NAMES utf8mb4;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS booking;
DROP TABLE IF EXISTS slot;
DROP TABLE IF EXISTS facility;
DROP TABLE IF EXISTS app_user;
DROP TABLE IF EXISTS department;
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE department (
    department_id INT NOT NULL AUTO_INCREMENT,
    department_name VARCHAR(100) NOT NULL,
    CONSTRAINT pk_department PRIMARY KEY (department_id),
    CONSTRAINT uq_department_name UNIQUE (department_name)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci;

CREATE TABLE app_user (
    user_id INT NOT NULL AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL,
    department_id INT NOT NULL,
    CONSTRAINT pk_app_user PRIMARY KEY (user_id),
    CONSTRAINT uq_app_user_username UNIQUE (username),
    CONSTRAINT uq_app_user_email UNIQUE (email),
    CONSTRAINT chk_app_user_role CHECK (role IN ('student', 'staff', 'administrator')),
    CONSTRAINT fk_app_user_department FOREIGN KEY (department_id) REFERENCES department (department_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci;

CREATE TABLE facility (
    facility_id INT NOT NULL AUTO_INCREMENT,
    facility_name VARCHAR(100) NOT NULL,
    facility_type VARCHAR(30) NOT NULL,
    capacity SMALLINT UNSIGNED NOT NULL,
    location VARCHAR(150) NOT NULL,
    CONSTRAINT pk_facility PRIMARY KEY (facility_id),
    CONSTRAINT uq_facility_name UNIQUE (facility_name),
    CONSTRAINT chk_facility_type CHECK (facility_type IN ('Classroom', 'Laboratory', 'Sports Hall')),
    CONSTRAINT chk_facility_capacity CHECK (capacity > 0)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci;

CREATE TABLE slot (
    slot_code CHAR(2) NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    CONSTRAINT pk_slot PRIMARY KEY (slot_code),
    CONSTRAINT chk_slot_order CHECK (start_time < end_time)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci;

CREATE TABLE booking (
    booking_id INT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    facility_id INT NOT NULL,
    booking_date DATE NOT NULL,
    slot_code CHAR(2) NOT NULL,
    status VARCHAR(10) NOT NULL DEFAULT 'PENDING',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    -- A database-level guard for R7: only APPROVED rows have a non-NULL
    -- guard value, so the UNIQUE key below permits at most one per slot.
    approved_guard TINYINT GENERATED ALWAYS AS
        (CASE WHEN status = 'APPROVED' THEN 1 ELSE NULL END) STORED,
    CONSTRAINT pk_booking PRIMARY KEY (booking_id),
    CONSTRAINT fk_booking_user FOREIGN KEY (user_id) REFERENCES app_user (user_id),
    CONSTRAINT fk_booking_facility FOREIGN KEY (facility_id) REFERENCES facility (facility_id),
    CONSTRAINT fk_booking_slot FOREIGN KEY (slot_code) REFERENCES slot (slot_code),
    CONSTRAINT chk_booking_status CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'CANCELLED')),
    CONSTRAINT uq_one_approved UNIQUE (facility_id, booking_date, slot_code, approved_guard)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci;
