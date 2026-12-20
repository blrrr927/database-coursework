# CampusBook — COMP4128 coursework exemplar

Campus Facility Booking and Approval System for **COMP4128 Databases, Interfaces and Software Design Principles**.



## 1. Prerequisites

- Docker Desktop with Docker Compose v2
- A web browser
- An internet connection for the first image build, unless the COMP4128 teaching image is already available locally
- All commands below are run from this project folder, the folder containing `docker-compose.yml`

The supplied COMP4128 starter is kept in its original layout. Its image versions and default ports are unchanged:

- PHP 8.2 + Apache, MariaDB 11.4, phpMyAdmin 5.2.2
- Application: <http://localhost:8080>
- phpMyAdmin: <http://localhost:8081>

The database files are kept in `mariadb-data/`, which Docker creates on first start. That runtime folder is **not** part of the submission.

## 2. First-time setup

### 2.1 Start the supplied stack

```console
docker compose up -d --build
docker compose ps
```

Wait until the three services are running. If the teaching image is already present locally and image metadata cannot be fetched, the cached-image equivalent is:

```console
docker compose up -d --no-build
docker compose ps
```

On a brand-new `mariadb-data/` directory, MariaDB initialises its files for a few seconds after the container first reports as started. Wait until its configured account actually answers before importing; otherwise the first command can briefly report “Access denied”:

```console
until docker compose exec -T mariadb mariadb -uroot -prootpwd -e "SELECT 1" >/dev/null 2>&1; do sleep 1; done
```

### 2.2 Import the SQL scripts in order

Run these three commands from the project root. Each script also starts with `USE campus_booking`, so no database name needs to be supplied separately.

```console
docker compose exec -T mariadb mariadb -uroot -prootpwd < sql/schema.sql
docker compose exec -T mariadb mariadb -uroot -prootpwd < sql/sample_data.sql
docker compose exec -T mariadb mariadb -uroot -prootpwd < sql/queries.sql
```

- `schema.sql` creates the `campus_booking` database, five tables, foreign keys, checks and the optional unique guard for R7.
- `sample_data.sql` loads the six facilities, three departments, seven users and 15 bookings.
- `queries.sql` demonstrates INSERT/UPDATE/DELETE inside a transaction that is rolled back, then runs the four required reporting queries. Running it is optional for using the app and does not change the seed rows.

### 2.3 Open the application

Open <http://localhost:8080>. The root page sends a signed-out visitor to the login page. Sign in with one of the test accounts below.

## 3. Test accounts

All accounts are created by `sample_data.sql`. Only bcrypt password hashes are stored there; the plain test passwords below are the only plain-text credentials in the package.

| Username | Password | Full name | Role | Department |
|---|---|---|---|---|
| `admin` | `admin123` | Omar Hassan | administrator | Computer Science |
| `alice` | `student123` | Alice Chen | student | Computer Science |
| `ben` | `student123` | Ben Patel | student | Engineering |
| `chloe` | `student123` | Chloe Wong | student | Business |
| `david` | `staff123` | David Smith | staff | Computer Science |
| `emma` | `staff123` | Emma Brown | staff | Engineering |
| `farid` | `staff123` | Farid Khan | staff | Business |

These are deliberately simple local teaching credentials. Do not deploy this stack publicly or use real accounts or data with it.

## 4. What to try

1. Sign in as `alice` / `student123`.
2. Open **Facilities**. Six facilities are listed from MariaDB. Change **Filter by facility type** to Classroom, Laboratory, Sports Hall or All facilities; the list updates without a page reload.
3. Open **Request a booking**. Choose **Classroom A** and **2027-03-15**, then **Show approved slots**. Slot 09:00–10:00 is marked **Already approved**; the other five are available. This is the seeded R7 example.
4. Submit a request for a future date and one of the six fixed slots. It is saved as **PENDING**, and **My bookings** shows it. The cancel button asks for confirmation.
5. Sign in as `admin` / `admin123`. **Admin** shows PENDING requests with Approve and Reject buttons, followed by all bookings.
6. A useful conflict demonstration is to try approving David's pending request #2 for Classroom A on 2027-03-15 at 09:00–10:00. Alice's approved booking already occupies that facility/date/slot, so approval is blocked and request #2 stays PENDING.
7. Administrators can reject pending requests. Owners can cancel only their own PENDING or APPROVED bookings, even if the date has passed; the row remains with status CANCELLED. REJECTED and CANCELLED are final.

## 5. Stop, restart and reset

### Stop without deleting data

```console
docker compose stop
```

### Start the existing containers again

```console
docker compose start
```

Log in again after a restart because PHP session files are temporary. Bookings, users and facilities remain in `mariadb-data/`.

### Reset the database to the clean sample state

Run the first two import commands again. `schema.sql` drops and recreates only the application tables; it does not delete the whole MariaDB data directory.

```console
docker compose exec -T mariadb mariadb -uroot -prootpwd < sql/schema.sql
docker compose exec -T mariadb mariadb -uroot -prootpwd < sql/sample_data.sql
```

After this reset there are 15 baseline bookings. The seeded conflict pair is booking #1 (APPROVED) and #2 (PENDING). Passing `queries.sql` again is optional.

## 6. Project structure

```text
.
├── docker-compose.yml             supplied starter, unchanged images and ports
├── php-apache/
│   └── Dockerfile                 supplied PHP 8.2 Apache image definition
├── lab-files/                     supplied starter lab data (kept from starter)
├── html/                           document root mounted at /var/www/html
│   ├── index.php                   session-aware landing redirect
│   ├── login.php                   login form and password_verify()
│   ├── logout.php                  POST-only session logout
│   ├── facilities.php              Home / Facility List with JS type filter
│   ├── booking.php                 availability lookup and fixed-slot request form
│   ├── my_bookings.php             own bookings and owner-only cancellation
│   ├── admin.php                   pending approvals and all bookings
│   ├── css/style.css               responsive desktop/mobile styling
│   ├── js/app.js                   filter, validation, cancel confirmation
│   └── php/
│       ├── bootstrap.php           timezone and session setup
│       ├── db.php                  shared PDO connection
│       ├── auth.php                current user, require_login(), require_role()
│       ├── functions.php           escaping, CSRF, flash and view helpers
│       ├── header.php              shared navigation/layout start
│       └── footer.php              shared layout end
├── sql/
│   ├── schema.sql                  DDL and constraints
│   ├── sample_data.sql             seed data and password hashes
│   └── queries.sql                 DML demonstration and four required queries
├── tests/
│   └── http_test.py                optional end-to-end verification script
├── docs/                           report sources, diagrams, screenshots and verification evidence
├── 20905012_report.pdf             exemplar PDF report
├── 20905012.zip                    clean submission package with one 20905012/ root
└── README.md
```

The package uses student ID `20905012` for the ZIP name, root folder and report file. This authorised exemplar is not a student's own submitted work.

## 7. Design summary

### Data model

The relational schema has five tables: `department`, `app_user`, `facility`, `slot` and `booking`.

- `department` one-to-many `app_user`.
- `app_user` one-to-many `booking`.
- `facility` one-to-many `booking`.
- `slot` one-to-many `booking`.
- Booking resolves the many-to-many relationship between users and facilities. It stores the date, fixed slot code, status and creation time.

The explicit `slot` lookup table is justified because six start/end pairs are reused by many bookings; it removes a transitive dependency from the unnormalised `USER_BOOKINGS` relation. `department` removes the transitive dependency of department name on user. `facility` removes facility details from each booking.

`booking.approved_guard` is a generated column: it is `1` only when status is `APPROVED`, otherwise `NULL`. The unique key `(facility_id, booking_date, slot_code, approved_guard)` enforces at most one approved booking per slot at database level (R7). Multiple PENDING rows still work because `NULL` values are distinct. The application also checks before approving and shows a clear message.

### Assumptions

1. Every user belongs to exactly one seeded department; the department is not editable by the user.
2. One user cannot hold two active (PENDING or APPROVED) requests for the same facility, date and slot. After a request becomes REJECTED or CANCELLED, the user may submit a new request. This also makes a double submission fail gracefully.
3. A user may hold pending requests for different slots or facilities. Pending requests are allowed for an already approved slot; they cannot be approved while that other booking remains approved.
4. Guests have no public facility list or booking access; all application pages except login require a session.
5. Administrators review bookings but do not make them, so the booking form and My bookings are restricted to students and staff.

### Validation and security choices

- Dates are compared with today's date in Asia/Shanghai in PHP. JavaScript repeats the checks only for usability.
- Server validation rejects missing fields, unknown or non-numeric facility IDs, slots outside S1–S6, invalid dates and dates not later than today. A failed validation returns an error and inserts no row.
- All state-changing actions use POST. Successful requests use Post/Redirect/Get. Every state-changing form also carries a session CSRF token.
- Login uses `password_verify()` against bcrypt hashes. A failed login gives the generic message “Invalid username or password.”
- `require_role()` is called at the top of every protected page, including POST actions. Hidden buttons are not access control.
- SQL with user/request values uses PDO prepared statements with native prepares. All database text is escaped with `htmlspecialchars()` through `e()` before HTML output.
- Approval and cancellation use a transaction and row lock; the approval conflict is checked before UPDATE. The database unique guard is a second line of defence.
- A cancelled or rejected row remains in the table; no DELETE is used by the application.

## 8. Optional automated verification

The end-to-end test helper uses only Python's standard library plus Docker. With the stack running and after the SQL import:

```console
python3 tests/http_test.py
```

It resets the database before and after the run. It covers seed requirements, authentication, all tests T1–T8, direct-URL/edited-form attacks, database constraints, logout and persistence across `docker compose stop` / `start`. Its latest JSON evidence is in `docs/evidence/http_test_results.json`. The separate Chromium/Playwright UI pass (JavaScript filter, client validation messages, confirmation dialog, approved-slot display and 375 px overflow measurements) is recorded in `docs/evidence/ui_test_results.json`; screenshots used in the report are under `docs/assets/screens/`.

## 9. Known limitations

- No self-registration, password reset, facility editing, recurring/same-day bookings, notifications, payments or analytics; these are explicitly outside the required scope.
- The approval conflict rule uses the specified exact facility/date/slot comparison, not a general interval-overlap algorithm.
- The interface is intentionally small and server-rendered. Lists are not paginated because the sample data is small; the admin page shows all bookings on one page.
- This is a local teaching stack using its simple default database credentials. It is not hardened for public deployment. HTTPS, secure cookies, rate limiting and production account management are out of scope.
- PHP sessions are stored by the container and are not a substitute for the MariaDB persistence check. Users may need to sign in again after a container restart, while booking data remains.
- No concurrent-writer load test is included; the transaction/lock plus unique guard are the concurrency safeguards for approval.

## 10. Authorised AI-use statement

No AI involved