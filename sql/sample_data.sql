-- COMP4128 coursework: sample data
-- Run after schema.sql. All bookings fall between 1 March and 30 June 2027.

USE campus_booking;
SET NAMES utf8mb4;

INSERT INTO department (department_id, department_name) VALUES
    (1, 'Computer Science'),
    (2, 'Engineering'),
    (3, 'Business');

-- Passwords are stored as bcrypt hashes. Plain test passwords are in README.md.
INSERT INTO app_user (user_id, username, full_name, email, password_hash, role, department_id) VALUES
    (1, 'admin', 'Omar Hassan', 'admin@campus.test', '$2y$10$AYT444Sw4EqWqNSEOhUMeej/SCo4fAAhhVGKYv4xOVCGOGXLZEJNO', 'administrator', 1),
    (2, 'alice', 'Alice Chen', 'alice@campus.test', '$2y$10$.y9ApW.4XjctAmAPh7dzbuUZZ9mrGkGxrGyUV29zGLycB/1lHWgXy', 'student', 1),
    (3, 'ben', 'Ben Patel', 'ben@campus.test', '$2y$10$.y9ApW.4XjctAmAPh7dzbuUZZ9mrGkGxrGyUV29zGLycB/1lHWgXy', 'student', 2),
    (4, 'chloe', 'Chloe Wong', 'chloe@campus.test', '$2y$10$.y9ApW.4XjctAmAPh7dzbuUZZ9mrGkGxrGyUV29zGLycB/1lHWgXy', 'student', 3),
    (5, 'david', 'David Smith', 'david@campus.test', '$2y$10$JczIcb3jPQrZ0nZGJ83KBeKhivOKPF6XMxZ45fgXLK3x6L4q0KRRa', 'staff', 1),
    (6, 'emma', 'Emma Brown', 'emma@campus.test', '$2y$10$JczIcb3jPQrZ0nZGJ83KBeKhivOKPF6XMxZ45fgXLK3x6L4q0KRRa', 'staff', 2),
    (7, 'farid', 'Farid Khan', 'farid@campus.test', '$2y$10$JczIcb3jPQrZ0nZGJ83KBeKhivOKPF6XMxZ45fgXLK3x6L4q0KRRa', 'staff', 3);

INSERT INTO facility (facility_id, facility_name, facility_type, capacity, location) VALUES
    (1, 'Classroom A', 'Classroom', 40, 'Main Building, Room 101'),
    (2, 'Classroom B', 'Classroom', 35, 'Main Building, Room 102'),
    (3, 'Computing Lab', 'Laboratory', 30, 'Science Building, Lab 201'),
    (4, 'Science Lab', 'Laboratory', 24, 'Science Building, Lab 202'),
    (5, 'Sports Hall A', 'Sports Hall', 60, 'Sports Centre, Hall A'),
    (6, 'Sports Hall B', 'Sports Hall', 45, 'Sports Centre, Hall B');

INSERT INTO slot (slot_code, start_time, end_time) VALUES
    ('S1', '09:00:00', '10:00:00'),
    ('S2', '10:00:00', '11:00:00'),
    ('S3', '11:00:00', '12:00:00'),
    ('S4', '13:00:00', '14:00:00'),
    ('S5', '14:00:00', '15:00:00'),
    ('S6', '15:00:00', '16:00:00');

-- Booking 1 is APPROVED and booking 2 is PENDING for the same
-- facility, date and slot: this is the deliberate R7 conflict case.
-- Sports Hall B (facility 6) has no bookings, and Chloe (user 4) has none.
INSERT INTO booking
    (booking_id, user_id, facility_id, booking_date, slot_code, status, created_at)
VALUES
    (1, 2, 1, '2027-03-15', 'S1', 'APPROVED', '2026-11-10 09:00:00'),
    (2, 5, 1, '2027-03-15', 'S1', 'PENDING', '2026-11-12 10:15:00'),
    (3, 3, 2, '2027-03-16', 'S2', 'APPROVED', '2026-11-13 11:00:00'),
    (4, 2, 3, '2027-04-01', 'S3', 'PENDING', '2026-11-15 08:30:00'),
    (5, 6, 4, '2027-04-05', 'S4', 'REJECTED', '2026-11-18 14:10:00'),
    (6, 5, 5, '2027-04-10', 'S5', 'CANCELLED', '2026-11-20 09:05:00'),
    (7, 3, 1, '2027-04-12', 'S6', 'PENDING', '2026-11-21 15:20:00'),
    (8, 7, 2, '2027-04-15', 'S2', 'APPROVED', '2026-11-22 10:25:00'),
    (9, 2, 4, '2027-05-01', 'S1', 'REJECTED', '2026-11-24 12:00:00'),
    (10, 5, 3, '2027-05-03', 'S4', 'APPROVED', '2026-11-25 09:40:00'),
    (11, 6, 5, '2027-05-10', 'S2', 'CANCELLED', '2026-11-26 13:30:00'),
    (12, 3, 1, '2027-06-01', 'S1', 'APPROVED', '2026-11-27 11:45:00'),
    (13, 2, 5, '2027-06-07', 'S6', 'PENDING', '2026-11-30 16:00:00'),
    (14, 6, 2, '2027-06-12', 'S1', 'PENDING', '2026-12-01 10:05:00'),
    (15, 5, 2, '2027-06-18', 'S3', 'PENDING', '2026-12-02 13:20:00');
