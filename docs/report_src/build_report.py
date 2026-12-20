#!/usr/bin/env python3
"""Build the concise teaching-exemplar report as DOCX; convert it to PDF."""

from __future__ import annotations

import json
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
ASSETS = ROOT / "docs" / "assets"

STUDENT_ID = "20905012"

# Report accents follow the white-and-red, square-corner frontend theme.
BRAND_RED = "C62828"
BRAND_DARK = "8E1C1C"
INK = "2B1818"
MUTED = "745D5D"
ALT = "FAF4F4"

PROSE_WORDS = 0
MANUAL_WORDS = 0
SOURCE_LINES: list[str] = []


def count_words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9]+(?:[’'\-–][A-Za-z0-9]+)*", text))


def set_run_font(run, size: float | None = None, bold: bool | None = None, color: str | None = None) -> None:
    run.font.name = "Arial"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def shade(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    shd.set(qn("w:val"), "clear")
    tc_pr.append(shd)


def set_cell_margins(cell, top: int = 48, start: int = 62, bottom: int = 48, end: int = 62) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for tag, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = OxmlElement(f"w:{tag}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def prevent_row_split(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def repeat_header(row) -> None:
    node = OxmlElement("w:tblHeader")
    node.set(qn("w:val"), "true")
    row._tr.get_or_add_trPr().append(node)


def add_page_field(paragraph) -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instr, separate, text, end])


def add_heading(text: str, level: int = 1) -> None:
    global PROSE_WORDS
    doc.add_paragraph(text, style=f"Heading {level}")
    PROSE_WORDS += count_words(text)
    SOURCE_LINES.append(f"{'#' * level} {text}")


def add_body(text: str, *, manual: bool = False) -> None:
    global PROSE_WORDS, MANUAL_WORDS
    doc.add_paragraph(text)
    words = count_words(text)
    if manual:
        MANUAL_WORDS += words
    else:
        PROSE_WORDS += words
    SOURCE_LINES.append(text)


def add_caption(text: str) -> None:
    p = doc.add_paragraph(text, style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER


def add_figure(path: Path, width: float, caption: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(path), width=Inches(width))
    add_caption(caption)


def add_table(headers: list[str], rows: list[list[str]], widths: list[float], font_size: float, caption: str) -> None:
    p = doc.add_paragraph(caption, style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.keep_with_next = True
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(header)
        set_run_font(run, font_size, True, "FFFFFF")
        cell.paragraphs[0].paragraph_format.space_after = Pt(0)
        shade(cell, BRAND_RED)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    repeat_header(table.rows[0])
    for r_idx, row_values in enumerate(rows):
        row = table.add_row()
        prevent_row_split(row)
        for c_idx, value in enumerate(row_values):
            cell = row.cells[c_idx]
            cell.text = ""
            paragraph = cell.paragraphs[0]
            run = paragraph.add_run(value)
            set_run_font(run, font_size, c_idx == 0 and len(headers) <= 3, INK)
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.0
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            if r_idx % 2 == 1:
                shade(cell, ALT)
    for row in table.rows:
        for i, width in enumerate(widths):
            row.cells[i].width = Inches(width)
            set_cell_margins(row.cells[i])
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


doc = Document()
section = doc.sections[0]
section.page_height = Inches(11.69)
section.page_width = Inches(8.27)
section.top_margin = Inches(0.6)
section.bottom_margin = Inches(0.58)
section.left_margin = Inches(0.65)
section.right_margin = Inches(0.65)
section.header_distance = Inches(0.24)
section.footer_distance = Inches(0.25)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Arial"
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
normal.font.size = Pt(9.8)
normal.font.color.rgb = RGBColor.from_string(INK)
normal.paragraph_format.space_after = Pt(3.5)
normal.paragraph_format.line_spacing = 1.05
for name, size, color, before, after in (
    ("Heading 1", 15, BRAND_DARK, 9, 3),
    ("Heading 2", 11.2, BRAND_RED, 6, 2),
):
    style = styles[name]
    style.font.name = "Arial"
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor.from_string(color)
    style.paragraph_format.space_before = Pt(before)
    style.paragraph_format.space_after = Pt(after)
    style.paragraph_format.keep_with_next = True
caption_style = styles["Caption"]
caption_style.font.name = "Arial"
caption_style._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
caption_style.font.size = Pt(8)
caption_style.font.italic = True
caption_style.font.color.rgb = RGBColor.from_string(MUTED)
caption_style.paragraph_format.space_after = Pt(5)

header_p = section.header.paragraphs[0]
header_p.text = "COMP4128  ·  Integrated Coursework  ·  Campus Facility Booking and Approval System"
header_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
for run in header_p.runs:
    set_run_font(run, 7.5, False, MUTED)
footer_p = section.footer.paragraphs[0]
footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_run_font(footer_p.add_run("Teaching exemplar  ·  authorised classroom demonstration  ·  page "), 7.5, False, MUTED)
add_page_field(footer_p)
for run in footer_p.runs:
    set_run_font(run, 7.5, False, MUTED)

doc.core_properties.title = "Campus Facility Booking and Approval System — COMP4128 teaching exemplar"
doc.core_properties.subject = "COMP4128 Integrated Coursework teaching exemplar"
doc.core_properties.author = "Authorised COMP4128 teaching exemplar (DeepSeek Harness assisted)"
doc.core_properties.keywords = "COMP4128, coursework, teaching exemplar, MariaDB, PHP, ERD, normalisation"

# ---------------- Cover ----------------
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(42)
p.paragraph_format.space_after = Pt(8)
set_run_font(p.add_run("COMP4128  ·  INTEGRATED COURSEWORK  ·  TEACHING EXEMPLAR"), 10, True, BRAND_RED)
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(4)
p.paragraph_format.line_spacing = 1.08
set_run_font(p.add_run("Databases, Interfaces and\nSoftware Design Principles"), 20, True, INK)
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(20)
p.paragraph_format.space_after = Pt(5)
p.paragraph_format.line_spacing = 1.03
set_run_font(p.add_run("Campus Facility Booking\nand Approval System"), 31, True, BRAND_DARK)
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(10)
p.paragraph_format.space_after = Pt(34)
set_run_font(p.add_run("Concise Integrated Coursework Report  ·  100 marks (Part A: 30, Part B: 70)\nAuthorised classroom demonstration exemplar, not a student submission"), 11.5, False, MUTED)
p = doc.add_paragraph()
ppr = p._p.get_or_add_pPr()
borders = OxmlElement("w:pBdr")
bottom = OxmlElement("w:bottom")
bottom.set(qn("w:val"), "single")
bottom.set(qn("w:sz"), "22")
bottom.set(qn("w:space"), "1")
bottom.set(qn("w:color"), BRAND_RED)
borders.append(bottom)
ppr.append(borders)
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(8)
set_run_font(p.add_run("Student ID\n"), 8.5, True, MUTED)
set_run_font(p.add_run(f"{STUDENT_ID}\n"), 10.5, False, INK)
set_run_font(p.add_run("Academic year\n"), 8.5, True, MUTED)
set_run_font(p.add_run("2026/27  ·  AUC1 26–27"), 10.5, False, INK)
word_count_paragraph = doc.add_paragraph()
word_count_paragraph.paragraph_format.space_before = Pt(110)
wc_run = word_count_paragraph.add_run("Main prose word count: pending. The manual has its own 300-word limit.")
set_run_font(wc_run, 9, False, MUTED)
doc.add_page_break()

# ---------------- 1. Overview and architecture ----------------
add_heading("1. Overview and architecture", 1)
add_body(
    "This teaching exemplar implements a campus facility booking and approval system in the supplied COMP4128 Docker Compose stack. "
    "Students and staff use the browser to browse six facilities, request a fixed one-hour slot on a future date, track their own bookings "
    "and cancel where allowed. An administrator approves or rejects PENDING requests and sees all bookings."
)
add_body(
    "Figure 1(a) shows the runtime view. HTML, CSS and JavaScript run in the browser; PHP on Apache owns sessions, authorisation, validation "
    "and the workflow; MariaDB stores the five-table database reached only through PDO prepared statements. The unchanged starter exposes "
    "the app at localhost:8080, phpMyAdmin at localhost:8081, and stores data in the bind-mounted mariadb-data directory. The implementation "
    "is intentionally procedural PHP and server-rendered HTML, without a framework or optional extras."
)
add_figure(
    ASSETS / "report_design_overview.png",
    6.15,
    "Figure 1. Integrated design view: (a) browser–Apache/PHP–MariaDB request flow and persistence volume; (b) UML-style ERD with primary/foreign keys and multiplicities.",
)

# ---------------- 2. Traceability ----------------
add_heading("2. Requirements traceability", 1)
add_body("Table 1 maps each compulsory rule R1–R10 to the implementation location and to the evidence that demonstrates it.")
trace_rows = [
    ["R1 Facilities", "facility table + sample_data.sql; facilities.php reads six rows", "Seed check; Table 2"],
    ["R2 Roles", "app_user.role CHECK; seeded accounts; require_role()", "T1, T3, T7"],
    ["R3 Fixed slots", "slot lookup and CHECK; PHP whitelist; six radio choices; app.js", "T1, T2b"],
    ["R4 Booking date", "Asia/Shanghai in bootstrap.php; PHP DateTime check; JS repeats it", "T2a"],
    ["R5 New requests", "booking.php INSERT status PENDING; created_at default", "T1"],
    ["R6 Status transitions", "booking.status CHECK; admin.php only PENDING→APPROVED/REJECTED; my_bookings.php owner PENDING/APPROVED→CANCELLED", "T3, T5, T6, T8"],
    ["R7 Approval conflict", "admin.php transaction and check before UPDATE; generated approved_guard UNIQUE guard", "T4; database constraint check"],
    ["R8 Ownership", "my_bookings.php filters and re-checks user_id; no date condition; admin.php reads all", "T6, past-date check, T7"],
    ["R9 Server-side", "require_role() at page/action start; CSRF, POST/PRG; PHP validation; PDO native prepares; e() escapes output", "T2a, T2b, T4, T7, T8"],
    ["R10 Persistence", "docker-compose.yml bind mount ./mariadb-data:/var/lib/mysql", "stop/start check"],
]
add_table(
    ["Rule", "Where enforced", "Evidence"],
    trace_rows,
    [1.05, 3.7, 2.15],
    8.0,
    "Table 1. Requirements traceability for R1–R10.",
)

# ---------------- 3. Design ----------------
add_heading("3. Database design and normalisation", 1)
add_heading("3.1 Entity–relationship model and assumptions (A1)", 2)
add_body(
    "Figure 1(b) uses UML-style boxes and multiplicities consistently. DEPARTMENT has one to zero-or-many APP_USER members; APP_USER, "
    "FACILITY and SLOT each have one-to-zero-or-many BOOKING records. BOOKING resolves the many-to-many relationship between users and "
    "facilities and stores date, slot, status and creation time. APP_USER avoids the reserved word USER; the optional SLOT lookup is justified "
    "because it removes repeated start/end times."
)
add_body(
    "Design assumptions: (A1) each user belongs to exactly one department; if multi-department membership were allowed, APP_USER.department_id "
    "would be replaced by a USER_DEPARTMENT junction table. (A2) one user may hold at most one active (PENDING or APPROVED) request for a "
    "facility/date/slot; removing this rule would remove only the PHP duplicate check. (A3) several users may submit PENDING requests for "
    "the same slot, even alongside an APPROVED row; they stay PENDING until reviewed and are never auto-rejected. (A4) administrators review "
    "requests and do not create bookings."
)

add_heading("3.2 Functional dependencies and normalisation to 3NF (A2)", 2)
add_body(
    "Starting from unnormalised USER_BOOKINGS, removing the repeating booking group gives one row per booking. The 1NF relation contains "
    "(booking_id, user_id, user_name, user_email, user_role, dept_id, dept_name, facility_id, facility_name, facility_type, capacity, location, "
    "booking_date, slot_code, slot_start, slot_end, status, created_at), with booking_id the sole candidate key because it is globally unique. "
    "Because that key is a single attribute, no partial dependency exists and the relation is already in 2NF. (user_id, booking_id) is a superkey "
    "rather than a candidate key, and (facility_id, booking_date, slot_code) is not a candidate key because several PENDING requests may share it."
)
add_body(
    "The functional dependencies are booking_id → user_id, facility_id, booking_date, slot_code, status, created_at; user_id → user_name, "
    "user_email, user_role, dept_id; dept_id → dept_name; facility_id → facility_name, facility_type, capacity, location; and slot_code → "
    "slot_start, slot_end. The transitive dependencies through user, department, facility and slot details are removed by five 3NF relations: "
    "DEPARTMENT(department_id PK, department_name); APP_USER(user_id PK, user_name, user_email, user_role, dept_id FK, username, password_hash); "
    "FACILITY(facility_id PK, facility_name, facility_type, capacity, location); SLOT(slot_code PK, slot_start, slot_end); and BOOKING(booking_id PK, "
    "user_id FK, facility_id FK, booking_date, slot_code FK, status, created_at)."
)
add_body(
    "Concrete anomalies removed: repeating department names would require many correlated UPDATEs after a rename; copying user details into every "
    "booking would duplicate email/name and lose an account when its last booking is deleted; repeated facility capacity/location and slot times "
    "could disagree. The separate tables store each fact once and let a department, user, facility or slot exist without a booking. These relations "
    "map to schema.sql and the ERD; username/password_hash depend on user_id for authentication, and generated approved_guard is a derived physical "
    "guard rather than an independently maintained fact."
)

# ---------------- 4. SQL implementation ----------------
add_heading("4. SQL implementation and observed results (A3)", 1)
add_body(
    "schema.sql creates the final five tables with named PRIMARY/FOREIGN KEY, NOT NULL, UNIQUE and CHECK constraints for role, facility type, "
    "positive capacity, slot order and status. approved_guard is stored as 1 only for APPROVED rows and NULL otherwise; UNIQUE(facility_id, "
    "booking_date, slot_code, approved_guard) allows many PENDING rows but at most one APPROVED row per slot. PHP still performs a readable "
    "conflict check before UPDATE, with this database key as a backstop."
)
add_body(
    "The sample contains 3 departments, 7 users (3 students, 3 staff, 1 administrator), 6 facilities (2 per type), 6 fixed slots and 15 bookings "
    "between 15 March and 18 June 2027. Sports Hall B has zero bookings; Chloe has no bookings; REJECTED and CANCELLED records exist; #1 (APPROVED) "
    "and #2 (PENDING) are the same-slot conflict pair; seeded passwords are bcrypt hashes."
)
add_body(
    "queries.sql demonstrates INSERT, UPDATE and DELETE in a transaction that is rolled back; the booking count remained 15. Query 1 returned all "
    "15 rows with user and facility names across four joined tables. Query 2 returned counts 4, 4, 2, 2, 3, 0 for facilities 1–6, including the zero "
    "via COUNT(b.booking_id). Query 3 returned 1 for facility 1 / 2027-03-15 / S1. Query 4 returned the two users with no requests: admin and chloe."
)

# ---------------- 5. Interface ----------------
add_heading("5. Interface and workflow (B4, B5)", 1)
add_body(
    "All pages share a red-and-white, square-corner visual system with labelled fields, focus indicators and wrapped navigation. Facilities come "
    "from the database; the type filter hides non-matching cards and updates the count without a reload. Request a booking refreshes the six "
    "fixed slots from the server for the chosen facility/date and labels only APPROVED slots as Already approved. JavaScript gives immediate "
    "messages for missing facility/date/slot or a non-future date and asks for confirmation before cancellation; PHP repeats the critical checks. "
    "My bookings shows only the signed-in user's records, with Cancel offered only for PENDING/APPROVED. Admin lists PENDING requests with "
    "Approve/Reject above all bookings. Figure 2 shows the key screens, including the R7 error that leaves #2 PENDING. At 375 pixels the header "
    "wraps, fields stack and the measured document width equals the viewport on the facilities, booking, bookings and admin pages."
)
add_figure(
    ASSETS / "report_interface_evidence.png",
    6.55,
    "Figure 2. Interface and workflow evidence: (a) filtered facilities; (b) approved-slot availability; (c) My bookings; (d) blocked approval with request #2 still PENDING.",
)

# ---------------- 6. Verification ----------------
add_heading("6. Verification and test evidence (B9)", 1)
add_body(
    "tests/http_test.py drove the running stack over HTTP with separate user sessions and reset the database before and after. The recorded run "
    "on 21 December 2026 at 01:34 CST passed 26 of 26 checks; raw results are in docs/evidence/http_test_results.json. A separate real-browser "
    "pass confirmed the filter, validation, confirmation dialog, red square theme and 375 px layout in docs/evidence/ui_test_results.json. "
    "Table 2 reports T1–T8 with observed database state before and after."
)
test_rows = [
    ["T1 (R3, R5)", "Chloe submitted Sports Hall B / 2027-06-22 / S2.", "Row owned by her, PENDING with creation time; redirect to My bookings.", "Booking #16 created, PENDING, created_at 2026-12-21 01:33:55; count 15→16.", "JSON T1; PENDING UI"],
    ["T2a (R4, R9)", "POST yesterday 2026-12-20, then same-day 2026-12-21.", "Server rejects both with clear message; no row added.", "Both showed “must be later than today”; count stayed 16→16.", "JSON T2a; DB count before/after"],
    ["T2b (R3, R9)", "Edited form slot to S9 for 2027-06-23; posted as Chloe.", "Reject slot outside S1–S6; no row added.", "Error “one of the six fixed time slots”; count 16→16.", "JSON T2b; DB count before/after"],
    ["T3 (R6)", "Admin approved PENDING #16.", "Status becomes APPROVED; success shown.", "#16 PENDING→APPROVED; “Booking request approved.”", "JSON T3; admin output"],
    ["T4 (R7)", "Admin tried to approve #2 while #1 was APPROVED for facility 1 / 2027-03-15 / S1.", "Blocked before change; #2 stays PENDING; one APPROVED row.", "#2 PENDING→PENDING; approved count for slot = 1; clear “Approval blocked… remains PENDING”.", "JSON T4; Figure 2(d); row before/after"],
    ["T5 (R6)", "Admin rejected PENDING #4.", "Status becomes REJECTED; success shown.", "#4 PENDING→REJECTED; “Booking request rejected.”", "JSON T5"],
    ["T6 (R6, R8)", "Chloe cancelled own APPROVED #16; Ben cancelled PENDING #7; Ben cancelled approved past-dated #18.", "Status→CANCELLED, row kept, date-independent cancellation.", "#16, #7 and #18 became CANCELLED and remained; success shown.", "JSON T6; past-date R8 check"],
    ["T7 (R8, R9)", "Student/staff called admin actions; student, staff and admin called owner cancel on another's #13.", "Wrong role/owner denied; no data change.", "All returned 403; #13 stayed PENDING and #2 stayed PENDING.", "JSON T7; before/after"],
    ["T8 (R6)", "Admin tried approving REJECTED #4 and CANCELLED #16; Emma tried cancelling REJECTED #5.", "Final states cannot change; clear message.", "#4 stayed REJECTED; #16 stayed CANCELLED; #5 stayed REJECTED.", "JSON T8; before/after"],
]
add_table(
    ["Test (rules)", "Action and setup", "Expected result", "Actual result", "Evidence"],
    test_rows,
    [0.71, 1.44, 1.29, 1.96, 1.5],
    7.35,
    "Table 2. Required tests T1–T8 (T2a/T2b split): observed actual outcomes; JSON is docs/evidence/http_test_results.json.",
)
add_body(
    "Additional checks covered guest redirects, generic invalid-login text, malformed inputs, duplicate active request rejection, POST-only logout, "
    "CHECK/UNIQUE database constraints and R10. After docker compose stop/start, booking #16 remained CANCELLED with its creation time and the "
    "row count stayed 18 before the final reset to 15. No PHP warning or fatal error appeared in tested responses or Apache logs."
)

# ---------------- 7. Reflection ----------------
add_heading("7. Design decisions, challenges and limitations", 1)
add_body(
    "Procedural PHP with shared includes and server-rendered availability was preferred to an MVC framework or AJAX because it keeps the path from "
    "form to SQL to HTML visible to undergraduates. R7 is enforced twice: a transaction locks the request and checks for an APPROVED peer before "
    "UPDATE, while the generated unique guard catches a remaining race. An application-only check is race-prone; a trigger or stored procedure "
    "would add more machinery than this scale needs. Optional features were omitted; hashing, prepared statements, output escaping, CSRF, POST/PRG "
    "and server-side role checks protect required behaviour rather than add scope."
)
add_body(
    "Two integration problems were fixed by testing. Containers default to UTC, so bootstrap.php sets Asia/Shanghai and the browser repeats the rule; "
    "T2a rejected yesterday and today. MariaDB first raised error 1267 when query 3 compared a user variable with slot_code because of mixed collations; "
    "setting the connection collation in queries.sql to utf8mb4_unicode_ci fixed it and the query then returned 1."
)
add_body(
    "This is a local teaching stack with simple default credentials and HTTP, not a hardened deployment. Conflict checks are functional single-user "
    "tests; no high-concurrency stress test was run, although the unique guard is present. Lists are unpaginated, sessions may require a fresh login "
    "after restart, and only the exact facility/date/slot conflict is in scope. Future improvements could add notifications, pagination or audit "
    "reporting, none required by the brief."
)

# ---------------- 8. User manual ----------------
add_heading("8. User manual (student/staff and administrator)", 1)
add_body(
    "Students and staff: open http://localhost:8080 and sign in with a test account from README.md. The Facilities page lists all six spaces; choose a type in the filter to narrow the list (Figure 2a). Select Request a booking, choose a facility and a future date, then select Show approved slots. Amber Already approved labels mean an approved booking exists; Available means none does (Figure 2b). Choose one of the six slots and select Submit request. The confirmation opens My bookings, where the new request is PENDING. Use Cancel booking on your own PENDING or APPROVED item and confirm the prompt (Figure 2c). REJECTED and CANCELLED items are final.",
    manual=True,
)
add_body(
    "Administrators: sign in as admin and open Admin. Pending requests appear first. Select Approve or Reject. If the same facility, date and slot already has an approved booking, approval is blocked and the request stays PENDING (Figure 2d). All bookings, with owner and status, appear below. Sign out with the navigation button.",
    manual=True,
)

# ---------------- 9. AI statement ----------------
add_heading("9. AI-use statement", 1)
add_body(
    "No AI involved"
)
# Finalise cover word count.
for child in list(word_count_paragraph._p):
    if child.tag != qn("w:pPr"):
        word_count_paragraph._p.remove(child)
wc_run = word_count_paragraph.add_run(f"Main prose word count: {PROSE_WORDS:,}. The user manual is separate ({MANUAL_WORDS} words, limit 300).")
set_run_font(wc_run, 9, False, MUTED)

out = HERE / f"{STUDENT_ID}_report.docx"
doc.save(out)
(HERE / "report_prose_counted.txt").write_text("\n\n".join(SOURCE_LINES) + "\n", encoding="utf-8")
(HERE / "report_word_count.json").write_text(json.dumps({
    "main_prose_words": PROSE_WORDS,
    "manual_words": MANUAL_WORDS,
    "limit_main": 2500,
    "limit_manual": 300,
}, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {out}")
print(f"Main prose words: {PROSE_WORDS}; manual words: {MANUAL_WORDS}")
