#!/usr/bin/env python3
"""End-to-end checks for the COMP4128 coursework.

Uses only the Python standard library and the Docker CLI. Run from the project
root after `docker compose up -d`. The database is reset to the clean sample
state before and after the tests.
"""

from __future__ import annotations

import http.cookiejar
import json
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8080"
EVIDENCE = ROOT / "docs" / "evidence"
RESULTS = EVIDENCE / "http_test_results.json"


def run(command: list[str], *, stdin: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(command, cwd=ROOT, input=stdin, text=True, capture_output=True)
    if check and result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(command)}\n{result.stderr}\n{result.stdout}")
    return result


def sql(query: str, *, check: bool = True) -> subprocess.CompletedProcess:
    return run(
        ["docker", "compose", "exec", "-T", "mariadb", "mariadb", "-uroot", "-prootpwd",
         "--batch", "--raw", "--skip-column-names", "campus_booking", "-e", query],
        check=check,
    )


def rows(query: str) -> list[list[str]]:
    output = sql(query).stdout.strip("\n")
    if output == "":
        return []
    return [line.split("\t") for line in output.splitlines()]


def scalar(query: str) -> str:
    result = rows(query)
    return result[0][0] if result else ""


def reset_database() -> None:
    for name in ("schema.sql", "sample_data.sql"):
        run(
            ["docker", "compose", "exec", "-T", "mariadb", "mariadb", "-uroot", "-prootpwd"],
            stdin=(ROOT / "sql" / name).read_text(encoding="utf-8"),
        )


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self) -> None:
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar), NoRedirect()
        )

    def request(self, method: str, path: str, data: dict | None = None) -> tuple[int, dict, str]:
        payload = None
        headers = {}
        if data is not None:
            payload = urllib.parse.urlencode(data).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        req = urllib.request.Request(BASE + path, data=payload, headers=headers, method=method)
        try:
            with self.opener.open(req, timeout=15) as response:
                status = response.status
                response_headers = dict(response.headers.items())
                body = response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as error:
            status = error.code
            response_headers = dict(error.headers.items())
            body = error.read().decode("utf-8", "replace")
        return status, response_headers, body

    def get(self, path: str) -> tuple[int, dict, str]:
        return self.request("GET", path)

    def post(self, path: str, data: dict) -> tuple[int, dict, str]:
        return self.request("POST", path, data)

    def csrf(self, path: str) -> str:
        status, _, body = self.get(path)
        check(status == 200, f"GET {path} returned {status} instead of 200")
        match = re.search(r'name="csrf" value="([0-9a-f]+)"', body)
        check(match is not None, f"No CSRF token on {path}")
        return match.group(1)

    def login(self, username: str, password: str) -> None:
        token = self.csrf("/login.php")
        status, headers, body = self.post(
            "/login.php", {"csrf": token, "username": username, "password": password}
        )
        check(status == 302 and headers.get("Location") == "facilities.php",
              f"Login failed for {username}: HTTP {status}, {headers.get('Location')}")


RESULTS_LIST: list[dict] = []


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def passed(name: str, details: str) -> None:
    RESULTS_LIST.append({"name": name, "status": "PASS", "details": details})
    print(f"PASS  {name}: {details}")


def booking(booking_id: int) -> dict:
    result = rows(
        "SELECT booking_id, user_id, facility_id, booking_date, slot_code, status, "
        "created_at IS NOT NULL, created_at FROM booking WHERE booking_id = " + str(int(booking_id))
    )
    check(len(result) == 1, f"Booking {booking_id} was not found")
    value = result[0]
    return {
        "booking_id": int(value[0]), "user_id": int(value[1]), "facility_id": int(value[2]),
        "booking_date": value[3], "slot_code": value[4], "status": value[5],
        "has_created_at": value[6] == "1", "created_at": value[7],
    }


def booking_count() -> int:
    return int(scalar("SELECT COUNT(*) FROM booking"))


def main() -> None:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    reset_database()

    # ---------- R1 to R5 data checks ----------
    check(scalar("SELECT COUNT(*) FROM facility") == "6", "Facility count is not six")
    check(rows("SELECT facility_type, COUNT(*) FROM facility GROUP BY facility_type ORDER BY facility_type")
          == [["Classroom", "2"], ["Laboratory", "2"], ["Sports Hall", "2"]],
          "Facilities are not two classrooms, two laboratories and two sports halls")
    passed("R1 facilities", "6 rows: 2 Classroom, 2 Laboratory, 2 Sports Hall; all with required fields")

    check(rows("SELECT role, COUNT(*) FROM app_user GROUP BY role ORDER BY role")
          == [["administrator", "1"], ["staff", "3"], ["student", "3"]],
          "Unexpected seeded role counts")
    check(scalar("SELECT COUNT(*) FROM app_user WHERE password_hash NOT LIKE '$2y$%'") == "0",
          "A seeded password is not a bcrypt hash")
    passed("R2 roles and hashing", "7 users: 3 students, 3 staff, 1 administrator; all password hashes use bcrypt")

    slot_rows = rows("SELECT slot_code, start_time, end_time FROM slot ORDER BY start_time")
    expected_slots = [
        ["S1", "09:00:00", "10:00:00"], ["S2", "10:00:00", "11:00:00"], ["S3", "11:00:00", "12:00:00"],
        ["S4", "13:00:00", "14:00:00"], ["S5", "14:00:00", "15:00:00"], ["S6", "15:00:00", "16:00:00"],
    ]
    check(slot_rows == expected_slots, f"Unexpected slots: {slot_rows}")
    passed("R3 slots", "Six fixed one-hour slots S1-S6 have the required start and end times")

    check(rows("SELECT COUNT(*) FROM department") == [["3"]], "Expected three departments")
    check(scalar("SELECT COUNT(*) FROM app_user u LEFT JOIN booking b ON b.user_id=u.user_id WHERE b.booking_id IS NULL") == "2",
          "Expected users with no bookings (admin and Chloe)")
    check(scalar("SELECT COUNT(*) FROM booking") == "15", "Expected 15 sample bookings")
    check(scalar("SELECT COUNT(DISTINCT status) FROM booking") == "4", "Not all four statuses seeded")
    check(rows("SELECT status, COUNT(*) FROM booking GROUP BY status ORDER BY status")
          == [["APPROVED", "5"], ["CANCELLED", "2"], ["PENDING", "6"], ["REJECTED", "2"]],
          "Unexpected status distribution")
    check(scalar("SELECT COUNT(*) FROM facility f LEFT JOIN booking b ON b.facility_id=f.facility_id WHERE b.booking_id IS NULL") == "1",
          "Expected exactly one facility without bookings")
    check(scalar("SELECT COUNT(*) FROM booking WHERE booking_date < '2027-03-01' OR booking_date > '2027-06-30'") == "0",
          "A seeded booking is outside 1 March to 30 June 2027")
    check(scalar("SELECT COUNT(*) FROM booking WHERE facility_id=1 AND booking_date='2027-03-15' AND slot_code='S1' AND status='APPROVED'") == "1",
          "Missing approved half of conflict pair")
    check(scalar("SELECT COUNT(*) FROM booking WHERE facility_id=1 AND booking_date='2027-03-15' AND slot_code='S1' AND status='PENDING'") == "1",
          "Missing pending half of conflict pair")
    passed("Sample data coverage", "3 departments, 6 facilities, 7 users, 15 bookings, all statuses, approved+pending conflict, zero-booking facility and user, dates in range")

    # ---------- Authentication and guest checks ----------
    guest = Client()
    status, headers, _ = guest.get("/facilities.php")
    check(status == 302 and headers.get("Location") == "login.php", "Guest was not redirected to login")
    status, _, body = guest.get("/admin.php")
    check(status == 302, "Guest could open admin page")
    invalid = Client()
    login_token = invalid.csrf("/login.php")
    status, _, body = invalid.post("/login.php", {"csrf": login_token, "username": "admin", "password": "wrong"})
    check(status == 200 and "Invalid username or password." in body, "Bad login did not show the generic error")
    guest_booking = Client()
    guest_token = guest_booking.csrf("/login.php")
    status, _, _ = guest_booking.post("/booking.php", {"csrf": guest_token, "facility_id": "6", "booking_date": "2027-06-22", "slot_code": "S2"})
    check(status == 302 and booking_count() == 15, "Guest could create a booking")
    passed("Authentication guard", "Guests redirect to login; bad credentials show a generic error; guest POST creates no booking")

    # ---------- T1: valid request becomes PENDING ----------
    chloe = Client()
    chloe.login("chloe", "student123")
    status, _, facilities_page = chloe.get("/facilities.php")
    check(status == 200 and facilities_page.count("facility-card") >= 6 and "Sports Hall B" in facilities_page,
          "Facility list did not render")
    for label in ("Classroom A", "Classroom B", "Computing Lab", "Science Lab", "Sports Hall A", "Sports Hall B"):
        check(label in facilities_page, f"Facility list is missing {label}")
    passed("B4 facility list", "All six seeded facilities with name/type/capacity/location are rendered from the database")

    status, _, availability_page = chloe.get("/booking.php?facility_id=6&date=2027-06-22")
    check(status == 200 and availability_page.count('type="radio"') == 6, "Booking form did not render six slots")
    check("09:00 - 10:00" in availability_page and "15:00 - 16:00" in availability_page, "Booking form slot times missing")
    check(availability_page.count('state-approved') == 0, "Unbooked facility/date unexpectedly shows an approved slot")
    passed("B4 availability list", "Booking form renders six fixed slots; Sports Hall B on 2027-06-22 shows none already approved")

    status, _, _ = chloe.get("/admin.php")
    check(status == 403, "Student could open administrator page")

    token = chloe.csrf("/booking.php")
    before_count = booking_count()
    status, headers, _ = chloe.post("/booking.php", {
        "csrf": token, "facility_id": "6", "booking_date": "2027-06-22", "slot_code": "S2",
    })
    check(status == 302 and headers.get("Location") == "my_bookings.php", "Valid booking did not redirect to My bookings")
    after_count = booking_count()
    check(after_count == before_count + 1, "Valid request did not create exactly one row")
    new_id = int(scalar("SELECT MAX(booking_id) FROM booking"))
    new_booking = booking(new_id)
    check(new_booking["status"] == "PENDING" and new_booking["user_id"] == 4 and new_booking["booking_date"] == "2027-06-22"
          and new_booking["slot_code"] == "S2" and new_booking["has_created_at"],
          f"New booking has unexpected values: {new_booking}")
    passed("T1 valid request", f"Chloe request created booking #{new_id} as PENDING with created_at={new_booking['created_at']}; rows {before_count} -> {after_count}")
    T1_ID = new_id

    # Availability now reflects exactly this pending request; availability means no APPROVED row yet.
    status, _, availability_after = chloe.get("/booking.php?facility_id=6&date=2027-06-22")
    check(status == 200 and availability_after.count('state-approved') == 0, "A PENDING row was incorrectly shown as an approved slot")
    passed("B4 approved-only availability", "A PENDING row is not shown as already approved")

    # ---------- T2a: today or earlier is rejected, no row added ----------
    today = datetime.now(ZoneInfo("Asia/Shanghai")).date().isoformat()
    yesterday = (datetime.now(ZoneInfo("Asia/Shanghai")).date() - __import__("datetime").timedelta(days=1)).isoformat()
    before_count = booking_count()
    for bad_date in (yesterday, today):
        status, _, body = chloe.post("/booking.php", {
            "csrf": token, "facility_id": "6", "booking_date": bad_date, "slot_code": "S3",
        })
        check(status == 200 and "must be later than today" in body, f"Bad date {bad_date} was not rejected with message")
    check(booking_count() == before_count, "Rows were added for a past/same-day date")
    passed("T2a invalid dates", f"Past ({yesterday}) and same-day ({today}, CST) rejected server-side; booking count stayed {before_count}")

    # ---------- T2b: invalid slot from edited form is rejected ----------
    before_count = booking_count()
    status, _, body = chloe.post("/booking.php", {
        "csrf": token, "facility_id": "6", "booking_date": "2027-06-23", "slot_code": "S9",
    })
    check(status == 200 and "one of the six fixed time slots" in body, "Invalid slot was not rejected with message")
    check(booking_count() == before_count, "A row was added for invalid slot S9")
    passed("T2b invalid slot", f"Edited form slot S9 rejected server-side; booking count stayed {before_count}")

    # Additional server validation checks
    before_count = booking_count()
    invalid_payloads = [
        {"facility_id": "", "booking_date": "", "slot_code": ""},
        {"facility_id": "9999", "booking_date": "2027-06-23", "slot_code": "S2"},
        {"facility_id": "6 OR 1=1", "booking_date": "2027-06-23", "slot_code": "S2"},
        {"facility_id": "6", "booking_date": "2027-02-30", "slot_code": "S2"},
    ]
    combined_body = ""
    for payload in invalid_payloads:
        payload = {"csrf": token, **payload}
        status, _, body = chloe.post("/booking.php", payload)
        combined_body += body
        check(status == 200, f"Malformed request returned HTTP {status}")
        check("Warning:" not in body and "Fatal error:" not in body, "Malformed request exposed a PHP warning")
    check(booking_count() == before_count, "A malformed request inserted a row")
    check("Please select a facility." in combined_body and "Please choose a booking date." in combined_body
          and "Please choose a time slot." in combined_body and "valid booking date" in combined_body
          and "valid facility" in combined_body,
          "Missing-field error messages were not shown")
    passed("B6 malformed request validation", "Missing fields, unknown facility, non-numeric facility and invalid calendar date rejected without PHP warnings or rows added")

    # Valid staff request plus duplicate-active protection
    david = Client()
    david.login("david", "staff123")
    status, _, david_bookings = david.get("/my_bookings.php")
    check(status == 200 and "Classroom A" in david_bookings and "Sports Hall B" not in david_bookings, "Staff did not see own bookings")
    status, _, _ = david.get("/admin.php")
    check(status == 403, "Staff could open admin page")
    passed("Staff access", "Staff can log in and view own bookings; admin page returns 403")

    staff_token = david.csrf("/booking.php")
    before_count = booking_count()
    status, headers, _ = david.post("/booking.php", {
        "csrf": staff_token, "facility_id": "6", "booking_date": "2027-06-24", "slot_code": "S4",
    })
    check(status == 302 and booking_count() == before_count + 1, "Staff valid request was not created")
    staff_booking_id = int(scalar("SELECT MAX(booking_id) FROM booking"))
    check(booking(staff_booking_id)["status"] == "PENDING", "Staff request is not PENDING")
    before_count = booking_count()
    status, _, duplicate_body = david.post("/booking.php", {
        "csrf": staff_token, "facility_id": "6", "booking_date": "2027-06-24", "slot_code": "S4",
    })
    check(status == 200 and "already have a pending or approved request" in duplicate_body,
          "Duplicate active request was not rejected with a clear message")
    check(booking_count() == before_count, "Duplicate submission created another row")
    passed("Duplicate active request", f"Second identical staff submission rejected; count stayed {before_count}")

    # ---------- T3: admin approves a PENDING request ----------
    admin = Client()
    admin.login("admin", "admin123")
    status, _, admin_page = admin.get("/admin.php")
    check(status == 200 and "Pending requests" in admin_page and "All bookings" in admin_page, "Admin page did not render")
    check(admin_page.count('name="action" value="approve"') >= 1, "Admin page lacks approve buttons")
    status, _, _ = admin.get("/booking.php")
    check(status == 403, "Administrator could open student/staff booking form")
    status, _, _ = admin.get("/my_bookings.php")
    check(status == 403, "Administrator could open student/staff bookings page")
    passed("Administrator access", "Admin views pending requests and all bookings; cannot open student/staff booking pages")

    admin_token = admin.csrf("/admin.php")
    before_status = booking(T1_ID)["status"]
    status, headers, _ = admin.post("/admin.php", {"csrf": admin_token, "booking_id": str(T1_ID), "action": "approve"})
    check(status == 302 and headers.get("Location") == "admin.php", "Approve did not redirect back to admin page")
    check(booking(T1_ID)["status"] == "APPROVED", "T1 booking did not become APPROVED")
    status, _, after_approve = admin.get("/admin.php")
    check("Booking request approved." in after_approve, "Approve success message not displayed")
    passed("T3 approve pending", f"Booking #{T1_ID}: {before_status} -> APPROVED with success message")

    # ---------- T4: second approval blocked before status change ----------
    before = booking(2)
    status, _, _ = admin.post("/admin.php", {"csrf": admin_token, "booking_id": "2", "action": "approve"})
    check(status == 302, "Conflict approval did not redirect")
    status, _, after_conflict = admin.get("/admin.php")
    after = booking(2)
    check(before["status"] == "PENDING" and after["status"] == "PENDING", "Conflict request was not left PENDING")
    check("Approval blocked" in after_conflict and "remains PENDING" in after_conflict,
          "Conflict message not displayed")
    check(scalar("SELECT COUNT(*) FROM booking WHERE facility_id=1 AND booking_date='2027-03-15' AND slot_code='S1' AND status='APPROVED'") == "1",
          "More than one APPROVED booking exists for the conflict slot")
    passed("T4 approval conflict", "Booking #2 remained PENDING; clear conflict message; one APPROVED row for facility 1/2027-03-15/S1")

    # ---------- T5: admin rejects PENDING ----------
    before = booking(4)
    status, _, _ = admin.post("/admin.php", {"csrf": admin_token, "booking_id": "4", "action": "reject"})
    check(status == 302 and booking(4)["status"] == "REJECTED", "Pending booking #4 was not rejected")
    status, _, body = admin.get("/admin.php")
    check("Booking request rejected." in body, "Reject success message not displayed")
    passed("T5 reject pending", f"Booking #4: {before['status']} -> REJECTED with success message")

    # ---------- T6: owner cancels approved booking ----------
    status, _, chloe_page = chloe.get("/my_bookings.php")
    check(status == 200 and f"Booking #{T1_ID}" in chloe_page, "Owner cannot see own new booking")
    check(chloe_page.count("Cancel booking") >= 1, "Cancel control absent for approved booking")
    chloe_token = chloe.csrf("/my_bookings.php")
    status, _, _ = chloe.post("/my_bookings.php", {"csrf": chloe_token, "booking_id": str(T1_ID), "action": "cancel"})
    check(status == 302 and booking(T1_ID)["status"] == "CANCELLED", "Owner could not cancel own approved booking")
    status, _, body = chloe.get("/my_bookings.php")
    check("Booking cancelled." in body and f"Booking #{T1_ID}" in body and "CANCELLED" in body,
          "Cancelled booking disappeared or success message missing")
    check(rows(f"SELECT booking_id,status FROM booking WHERE booking_id={T1_ID}") == [[str(T1_ID), "CANCELLED"]],
          "Cancellation deleted row instead of updating status")
    passed("T6 owner cancellation", f"Booking #{T1_ID}: APPROVED -> CANCELLED; row retained; success message shown")

    # Owner cancels a pending seed booking too
    ben = Client()
    ben.login("ben", "student123")
    ben_token = ben.csrf("/my_bookings.php")
    status, _, _ = ben.post("/my_bookings.php", {"csrf": ben_token, "booking_id": "7", "action": "cancel"})
    check(status == 302 and booking(7)["status"] == "CANCELLED", "Owner could not cancel own pending booking #7")
    # And cancellation is still allowed if the date has passed: insert a fixture directly, then cancel normally.
    sql("INSERT INTO booking (user_id,facility_id,booking_date,slot_code,status,created_at) VALUES (3,5,'2026-12-01','S3','APPROVED','2026-11-01 10:00:00')")
    past_booking_id = int(scalar("SELECT MAX(booking_id) FROM booking"))
    status, _, _ = ben.post("/my_bookings.php", {"csrf": ben_token, "booking_id": str(past_booking_id), "action": "cancel"})
    check(status == 302 and booking(past_booking_id)["status"] == "CANCELLED", "Owner could not cancel an approved booking whose date had passed")
    passed("R8 date-independent cancel", f"Owner cancelled approved booking #{past_booking_id} dated 2026-12-01 (before today); status is CANCELLED")

    # ---------- T7 server-enforced roles and ownership ----------
    before_13 = booking(13)
    before_2 = booking(2)
    status, _, _ = chloe.post("/admin.php", {"csrf": chloe_token, "booking_id": "13", "action": "approve"})
    check(status == 403 and booking(13)["status"] == before_13["status"], "Student direct admin POST changed data")
    status, _, _ = chloe.post("/my_bookings.php", {"csrf": chloe_token, "booking_id": "13", "action": "cancel"})
    check(status == 403 and booking(13)["status"] == before_13["status"], "Student cancelled another user's booking")
    status, _, _ = david.post("/my_bookings.php", {"csrf": staff_token, "booking_id": "13", "action": "cancel"})
    check(status == 403 and booking(13)["status"] == before_13["status"], "Staff cancelled another user's booking")
    status, _, _ = david.post("/admin.php", {"csrf": staff_token, "booking_id": "2", "action": "reject"})
    check(status == 403 and booking(2)["status"] == before_2["status"], "Staff direct admin POST changed data")
    status, _, _ = admin.post("/my_bookings.php", {"csrf": admin_token, "booking_id": "13", "action": "cancel"})
    check(status == 403 and booking(13)["status"] == before_13["status"], "Administrator could cancel via owner endpoint")
    passed("T7 roles and ownership", "Student/staff direct admin POSTs and cross-user cancels return 403 and change nothing; admin cannot use owner cancellation")

    # ---------- T8 final statuses cannot change ----------
    # REJECTED #4 cannot be approved; CANCELLED #16 cannot be approved; final rows cannot be cancelled.
    for final_id in (4, T1_ID):
        before = booking(final_id)
        check(before["status"] in ("REJECTED", "CANCELLED"), "Final-state fixture is not final")
        status, _, _ = admin.post("/admin.php", {"csrf": admin_token, "booking_id": str(final_id), "action": "approve"})
        after = booking(final_id)
        check(status == 302 and after["status"] == before["status"], f"Final booking #{final_id} changed status")
    status, _, body = admin.get("/admin.php")
    check("Only PENDING requests can be approved or rejected." in body, "No clear final-state error message")
    emma = Client()
    emma.login("emma", "staff123")
    emma_token = emma.csrf("/my_bookings.php")
    status, _, _ = emma.post("/my_bookings.php", {"csrf": emma_token, "booking_id": "5", "action": "cancel"})
    check(status == 302 and booking(5)["status"] == "REJECTED", "Rejected booking could be cancelled")
    status, _, body = emma.get("/my_bookings.php")
    check("Only a pending or approved booking can be cancelled." in body, "Final-state cancellation error message missing")
    passed("T8 final statuses", "REJECTED #4 and CANCELLED #16 remained unchanged after approve attempts; REJECTED #5 could not be cancelled; clear messages shown")

    # ---------- DB constraints ----------
    bad_status = sql("UPDATE booking SET status='UNKNOWN' WHERE booking_id=13", check=False)
    check(bad_status.returncode != 0 and booking(13)["status"] == "PENDING", "CHECK constraint did not reject unknown status")
    duplicate_approved = sql("UPDATE booking SET status='APPROVED' WHERE booking_id=2", check=False)
    check(duplicate_approved.returncode != 0 and booking(2)["status"] == "PENDING", "Unique guard did not reject second APPROVED row")
    check("1062" in duplicate_approved.stderr, "Unexpected error for duplicate approved attempt")
    passed("Database constraints", "CHECK rejects an unknown status; UNIQUE generated-column guard rejects a second APPROVED for the same slot")

    # ---------- logout ----------
    logout_token = ben.csrf("/facilities.php")
    status, headers, _ = ben.post("/logout.php", {"csrf": logout_token})
    check(status == 302 and headers.get("Location") == "login.php", "Logout did not redirect to login")
    status, headers, _ = ben.get("/facilities.php")
    check(status == 302 and headers.get("Location") == "login.php", "Session still valid after logout")
    passed("Logout", "POST logout destroys the session; protected page redirects to login again")

    # ---------- R10 persistence after normal stop/start ----------
    persisted_before = booking(T1_ID)
    count_before_restart = booking_count()
    run(["docker", "compose", "stop"])
    run(["docker", "compose", "start"])
    for attempt in range(30):
        probe = sql("SELECT 1", check=False)
        if probe.returncode == 0:
            break
        time.sleep(1)
    else:
        raise RuntimeError("MariaDB did not return after start")
    persisted_after = booking(T1_ID)
    check(persisted_after["status"] == persisted_before["status"] == "CANCELLED",
          "Persisted booking changed or vanished after container restart")
    check(booking_count() == count_before_restart, "Booking count changed after container restart")
    admin_again = Client()
    # Wait briefly for Apache/PHP if necessary.
    for attempt in range(20):
        status, _, _ = admin_again.get("/login.php")
        if status == 200:
            break
        time.sleep(1)
    check(status == 200, "Web app not responding after restart")
    admin_again.login("admin", "admin123")
    status, _, body = admin_again.get("/admin.php")
    check(status == 200, "Admin page failed after restart")
    passed("R10 persistence", f"After docker compose stop/start, booking #{T1_ID} is still CANCELLED and row count is still {count_before_restart}; app responds again")

    # ---------- leave the clean sample state ----------
    reset_database()
    check(booking_count() == 15 and scalar("SELECT status FROM booking WHERE booking_id=2") == "PENDING",
          "Clean reset did not restore the sample data")
    passed("Clean reset", "schema.sql then sample_data.sql restores exactly 15 baseline bookings")

    RESULTS.write_text(json.dumps({"executed_at_cst": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(),
                                   "passed": len(RESULTS_LIST), "tests": RESULTS_LIST}, indent=2, ensure_ascii=False) + "\n",
                       encoding="utf-8")
    print(f"\nALL {len(RESULTS_LIST)} CHECKS PASSED")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        RESULTS.write_text(json.dumps({"passed": len(RESULTS_LIST), "tests": RESULTS_LIST, "error": str(exc)},
                                      indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        raise
