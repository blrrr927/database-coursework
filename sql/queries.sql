-- COMP4128 coursework: DML demonstrations and the four required queries.
-- Run after schema.sql and sample_data.sql.

USE campus_booking;
-- Match the database collation so user variables compare cleanly with table columns.
SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci;

-- DML demonstration: the transaction is rolled back, so seed rows are unchanged.
START TRANSACTION;

-- INSERT a temporary pending request.
INSERT INTO booking (user_id, facility_id, booking_date, slot_code, status, created_at)
VALUES (4, 6, '2027-06-25', 'S3', 'PENDING', '2026-12-10 10:00:00');
SET @demo_booking_id = LAST_INSERT_ID();

-- UPDATE the temporary request to CANCELLED.
UPDATE booking
SET status = 'CANCELLED'
WHERE booking_id = @demo_booking_id;

-- DELETE the temporary row.
DELETE FROM booking
WHERE booking_id = @demo_booking_id;

ROLLBACK;

-- Query 1: all bookings with the user's name and the facility's name.
-- This joins four tables: booking, app_user, facility and slot.
SELECT
    b.booking_id,
    u.full_name AS user_name,
    f.facility_name,
    b.booking_date,
    s.slot_code,
    DATE_FORMAT(s.start_time, '%H:%i') AS start_time,
    DATE_FORMAT(s.end_time, '%H:%i') AS end_time,
    b.status
FROM booking AS b
JOIN app_user AS u ON u.user_id = b.user_id
JOIN facility AS f ON f.facility_id = b.facility_id
JOIN slot AS s ON s.slot_code = b.slot_code
ORDER BY b.booking_date, s.start_time, b.booking_id;

-- Query 2: number of bookings for each facility, including zero bookings.
SELECT
    f.facility_id,
    f.facility_name,
    COUNT(b.booking_id) AS booking_count
FROM facility AS f
LEFT JOIN booking AS b ON b.facility_id = f.facility_id
GROUP BY f.facility_id, f.facility_name
ORDER BY f.facility_id;

-- Query 3: whether the given facility, date and slot already has an APPROVED booking.
-- Change these three variables to check another slot.
SET @facility_id = 1;
SET @booking_date = '2027-03-15';
SET @slot_code = 'S1';

SELECT EXISTS (
    SELECT 1
    FROM booking
    WHERE facility_id = @facility_id
      AND booking_date = @booking_date
      AND slot_code = @slot_code
      AND status = 'APPROVED'
) AS has_approved_booking;

-- Query 4: users who have never made a booking request.
SELECT
    u.user_id,
    u.username,
    u.full_name,
    u.role
FROM app_user AS u
WHERE NOT EXISTS (
    SELECT 1
    FROM booking AS b
    WHERE b.user_id = u.user_id
)
ORDER BY u.user_id;
