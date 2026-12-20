#!/usr/bin/env python3

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
SCREENS = ASSETS / "screens"
ARIAL_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
BG = "#f9f4f4"
INK = "#2b1818"
ACCENT = "#8e1c1c"
BORDER = "#e0c4c4"


def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(ARIAL_BOLD, size)


def compose_design_overview() -> None:
    arch = Image.open(ASSETS / "architecture.png").convert("RGB")
    erd = Image.open(ASSETS / "erd.png").convert("RGB")

    width = 1800
    gap = 18
    arch = arch.resize((width, round(arch.height * width / arch.width)), Image.Resampling.LANCZOS)
    erd = erd.resize((width, round(erd.height * width / erd.width)), Image.Resampling.LANCZOS)
    height = arch.height + gap + erd.height
    canvas = Image.new("RGB", (width, height), BG)
    canvas.paste(arch, (0, 0))
    canvas.paste(erd, (0, arch.height + gap))
    canvas.save(ASSETS / "report_design_overview.png")


def compose_interface_evidence() -> None:
    canvas_w = 1800
    margin = 38
    gap = 24
    cell_w = (canvas_w - 2 * margin - gap) // 2
    label_h = 46
    top_pad = 34
    bottom_pad = 34

    panels = [
        ("(a) Facilities and type filter", SCREENS / "02_facilities.png", None),
        ("(b) Approved-slot availability", SCREENS / "04_booking_availability.png", None),
        ("(c) My bookings: statuses and cancel rules", SCREENS / "06_my_bookings.png", 1700),
        ("(d) R7 approval conflict", SCREENS / "08_admin_conflict.png", None),
    ]

    prepared: list[tuple[str, Image.Image]] = []
    for label, path, crop_h in panels:
        img = Image.open(path).convert("RGB")
        if crop_h is not None:
            img = img.crop((0, 0, img.width, crop_h))
        img = img.resize((cell_w, round(img.height * cell_w / img.width)), Image.Resampling.LANCZOS)
        prepared.append((label, img))

    row1_h = max(prepared[0][1].height, prepared[1][1].height)
    row2_h = max(prepared[2][1].height, prepared[3][1].height)
    canvas_h = top_pad + label_h + row1_h + gap + label_h + row2_h + bottom_pad
    canvas = Image.new("RGB", (canvas_w, canvas_h), BG)
    draw = ImageDraw.Draw(canvas)
    label_font = font(27)

    positions = [
        (margin, top_pad + label_h),
        (margin + cell_w + gap, top_pad + label_h),
        (margin, top_pad + label_h + row1_h + gap + label_h),
        (margin + cell_w + gap, top_pad + label_h + row1_h + gap + label_h),
    ]
    label_positions = [
        (margin, top_pad),
        (margin + cell_w + gap, top_pad),
        (margin, top_pad + label_h + row1_h + gap),
        (margin + cell_w + gap, top_pad + label_h + row1_h + gap),
    ]

    for (label, img), (x, y), (lx, ly) in zip(prepared, positions, label_positions):
        draw.text((lx, ly), label, font=label_font, fill=ACCENT)
        draw.rectangle((x - 2, y - 2, x + cell_w + 1, y + img.height + 1), outline=BORDER, width=2)
        canvas.paste(img, (x, y))

    canvas.save(ASSETS / "report_interface_evidence.png")


if __name__ == "__main__":
    compose_design_overview()
    compose_interface_evidence()
    print("Wrote", ASSETS / "report_design_overview.png")
    print("Wrote", ASSETS / "report_interface_evidence.png")
