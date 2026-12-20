#!/usr/bin/env python3

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
OUT.mkdir(parents=True, exist_ok=True)

ARIAL = "/System/Library/Fonts/Supplemental/Arial.ttf"
ARIAL_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

INK = "#2b1818"
MUTED = "#745d5d"
TEAL = "#c62828"
TEAL_DARK = "#8e1c1c"
BORDER = "#e6d3d3"
PAPER = "#ffffff"
BG = "#f9f4f4"
AMBER = "#c8791a"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(ARIAL_BOLD if bold else ARIAL, size=size)


def centered(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str, fnt, fill: str) -> None:
    box = draw.textbbox((0, 0), text, font=fnt)
    width, height = box[2] - box[0], box[3] - box[1]
    draw.text((xy[0] - width / 2, xy[1] - height / 2), text, font=fnt, fill=fill)


def pill(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, fnt, bg: str, fill: str, pad_x=14, pad_y=6) -> None:
    box = draw.textbbox((0, 0), text, font=fnt)
    width, height = box[2] - box[0], box[3] - box[1]
    x, y = xy
    draw.rounded_rectangle((x, y, x + width + 2 * pad_x, y + height + 2 * pad_y), radius=12, fill=bg)
    draw.text((x + pad_x, y + pad_y - box[1]), text, font=fnt, fill=fill)


def arrow(draw: ImageDraw.ImageDraw, points: list[tuple[int, int]], color=TEAL, width=8) -> None:
    draw.line(points, fill=color, width=width, joint="curve")
    # Filled triangular head at the final point.
    x1, y1 = points[-2]
    x2, y2 = points[-1]
    if abs(x2 - x1) >= abs(y2 - y1):
        direction = 1 if x2 > x1 else -1
        poly = [(x2, y2), (x2 - direction * 24, y2 - 16), (x2 - direction * 24, y2 + 16)]
    else:
        direction = 1 if y2 > y1 else -1
        poly = [(x2, y2), (x2 - 16, y2 - direction * 24), (x2 + 16, y2 - direction * 24)]
    draw.polygon(poly, fill=color)


def architecture() -> None:
    width, height = 1800, 820
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    draw.text((70, 42), "Deployment and request flow", font=font(44, True), fill=INK)
    draw.text((72, 100), "One Docker Compose stack on the local machine (default ports unchanged)", font=font(27), fill=MUTED)

    boxes = [
        (70, 230, 500, 285, "Browser", ["HTML / CSS / JavaScript", "Forms, facility filter", "Session cookie"]),
        (665, 230, 1125, 285, "PHP 8.2 / Apache", ["Server-side validation", "Sessions and role checks", "PDO prepared statements"]),
        (1325, 230, 1735, 285, "MariaDB 11.4", ["campus_booking", "5 relational tables", "Constraints + InnoDB"]),
    ]
    for x, y, w, h, title, lines in boxes:
        draw.rounded_rectangle((x, y, w, y + h), radius=26, fill=PAPER, outline=BORDER, width=4)
        draw.rounded_rectangle((x, y, w, y + 68), radius=26, fill=TEAL)
        draw.rectangle((x, y + 36, w, y + 68), fill=TEAL)
        draw.text((x + 28, y + 17), title, font=font(33, True), fill="white")
        yy = y + 96
        for line in lines:
            draw.text((x + 28, yy), line, font=font(25), fill=INK)
            yy += 48

    # Arrows between the three containers.
    arrow(draw, [(500, 345), (665, 345)], TEAL_DARK)
    arrow(draw, [(665, 430), (500, 430)], "#b14b4b")
    centered(draw, (582, 306), "HTTP request", font(23, True), TEAL_DARK)
    centered(draw, (582, 468), "HTML response", font(23, True), "#9d3a3a")

    arrow(draw, [(1125, 345), (1325, 345)], TEAL_DARK)
    arrow(draw, [(1325, 430), (1125, 430)], "#b14b4b")
    centered(draw, (1226, 306), "SQL / PDO", font(23, True), TEAL_DARK)
    centered(draw, (1226, 468), "result rows", font(23, True), "#9d3a3a")

    # Persistence volume and side service.
    draw.rounded_rectangle((1325, 575, 1735, 695), radius=22, fill="#fbe6e6", outline=BORDER, width=3)
    centered(draw, (1530, 608), "mariadb-data/  (bind-mounted volume)", font(24, True), TEAL_DARK)
    centered(draw, (1530, 652), "keeps records across stop/start (R10)", font(23), INK)
    arrow(draw, [(1530, 515), (1530, 575)], "#b14b4b", 6)

    draw.rounded_rectangle((70, 575, 500, 695), radius=22, fill="#fff3e4", outline="#e0bb8e", width=3)
    centered(draw, (285, 608), "Optional: phpMyAdmin 5.2.2", font(24, True), "#7b4a0c")
    centered(draw, (285, 652), "http://localhost:8081", font(24), INK)
    draw.line([(500, 620), (665, 620), (665, 515)], fill="#c8985e", width=5, joint="curve")

    draw.rounded_rectangle((665, 575, 1125, 695), radius=22, fill=PAPER, outline=BORDER, width=3)
    centered(draw, (895, 607), "Timezone: Asia/Shanghai", font(25, True), TEAL_DARK)
    centered(draw, (895, 652), "Dates are judged in China Standard Time (R4)", font(23), INK)

    image.save(OUT / "architecture.png")


def entity(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, title: str, attrs: list[tuple[str, str]]) -> int:
    header = 62
    row = 36
    h = header + 16 + row * len(attrs)
    draw.rounded_rectangle((x, y, x + w, y + h), radius=20, fill=PAPER, outline=BORDER, width=4)
    draw.rounded_rectangle((x, y, x + w, y + header), radius=20, fill=TEAL)
    draw.rectangle((x, y + 32, x + w, y + header), fill=TEAL)
    draw.text((x + 22, y + 14), title, font=font(31, True), fill="white")
    yy = y + header + 15
    for key, name in attrs:
        if key:
            color = "#9a5a0a" if key == "FK" else TEAL
            draw.text((x + 22, yy), key, font=font(23, True), fill=color)
        draw.text((x + 92, yy), name, font=font(25), fill=INK)
        yy += row
    return h


def relationship(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], name: str, name_pos: tuple[int, int], left_label: str, left_pos: tuple[int, int], right_label: str, right_pos: tuple[int, int]) -> None:
    draw.line([start, end], fill="#9a6666", width=6)
    centered(draw, name_pos, name, font(25, True), TEAL_DARK)
    centered(draw, left_pos, left_label, font(26, True), "#7a4a0b")
    centered(draw, right_pos, right_label, font(26, True), "#7a4a0b")


def erd() -> None:
    width, height = 1900, 1420
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    draw.text((70, 40), "Entity-Relationship Diagram (UML-style boxes and multiplicities)", font=font(42, True), fill=INK)
    draw.text((72, 94), "PK = primary key   FK = foreign key   multiplicities are shown at the ends of each association", font=font(25), fill=MUTED)

    dept = (50, 190, 380)
    dept_h = entity(draw, *dept, "DEPARTMENT", [("PK", "department_id"), ("", "department_name")])
    user = (680, 190, 520)
    user_h = entity(draw, *user, "APP_USER", [
        ("PK", "user_id"), ("", "username (UNIQUE)"), ("", "full_name"), ("", "email (UNIQUE)"),
        ("", "password_hash"), ("", "role"), ("FK", "department_id"),
    ])
    fac = (1390, 190, 440)
    fac_h = entity(draw, *fac, "FACILITY", [
        ("PK", "facility_id"), ("", "facility_name"), ("", "facility_type"),
        ("", "capacity"), ("", "location"),
    ])
    slot = (1390, 810, 440)
    slot_h = entity(draw, *slot, "SLOT", [("PK", "slot_code"), ("", "start_time"), ("", "end_time")])
    book = (585, 820, 565)
    book_h = entity(draw, *book, "BOOKING", [
        ("PK", "booking_id"), ("FK", "user_id"), ("FK", "facility_id"),
        ("", "booking_date"), ("FK", "slot_code"), ("", "status"), ("", "created_at"),
    ])

    # DEPARTMENT 1 ---- 0..* APP_USER : has members
    y = 285
    draw.line([(430, y), (680, y)], fill="#9a6666", width=6)
    centered(draw, (555, y - 24), "has members", font(23, True), TEAL_DARK)
    centered(draw, (462, y + 28), "1", font(28, True), "#7a4a0b")
    centered(draw, (650, y + 28), "0..*", font(28, True), "#7a4a0b")

    # APP_USER 1 ---- 0..* BOOKING : makes
    x = 850
    draw.line([(x, 190 + user_h), (x, 820)], fill="#9a6666", width=6)
    centered(draw, (x + 82, 650), "makes", font(25, True), TEAL_DARK)
    centered(draw, (x + 46, 555), "1", font(28, True), "#7a4a0b")
    centered(draw, (x + 78, 782), "0..*", font(28, True), "#7a4a0b")

    # FACILITY 1 ---- 0..* BOOKING : is booked in
    points = [(1610, 190 + fac_h), (1610, 690), (1030, 690), (1030, 820)]
    draw.line(points, fill="#9a6666", width=6, joint="curve")
    centered(draw, (1320, 654), "is booked in", font(25, True), TEAL_DARK)
    centered(draw, (1652, 485), "1", font(28, True), "#7a4a0b")
    centered(draw, (1090, 785), "0..*", font(28, True), "#7a4a0b")

    # SLOT 1 ---- 0..* BOOKING : is used by
    sy = 910
    draw.line([(1390, sy), (1150, sy)], fill="#9a6666", width=6)
    centered(draw, (1270, sy - 27), "is used by", font(23, True), TEAL_DARK)
    centered(draw, (1348, sy + 30), "1", font(28, True), "#7a4a0b")
    centered(draw, (1200, sy + 30), "0..*", font(28, True), "#7a4a0b")

    # Design note.
    draw.rounded_rectangle((50, 1210, 1850, 1360), radius=20, fill=PAPER, outline=BORDER, width=3)
    draw.text((78, 1230), "Relationships", font=font(27, True), fill=TEAL_DARK)
    draw.text((78, 1275), "DEPARTMENT 1 : 0..* APP_USER     APP_USER 1 : 0..* BOOKING     FACILITY 1 : 0..* BOOKING     SLOT 1 : 0..* BOOKING", font=font(24), fill=INK)
    draw.text((78, 1318), "BOOKING resolves the many-to-many USER–FACILITY relationship. Implementation adds generated approved_guard (derived; not a logical attribute).", font=font(23), fill=MUTED)

    image.save(OUT / "erd.png")


if __name__ == "__main__":
    architecture()
    erd()
    print("Wrote", OUT / "architecture.png")
    print("Wrote", OUT / "erd.png")
