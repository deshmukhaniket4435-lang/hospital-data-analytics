"""
MedCare BI Enterprise - 1920x1080 ERP Canvas Background Generator
Generates crisp 16:9 Widescreen PNG background templates for all 8 Power BI pages:
  - Left Navigation Sidebar (#0F3D3E, 240px) with active page pill (#0D9488)
  - Top Header & Global Slicer Bar (#FFFFFF, 110px) with 6 slicer slots + Reset button
  - Soft Cool Slate (#F1F5F9) canvas with White (#FFFFFF) cards, 8px corner radius,
    subtle #E2E8F0 borders, and 3px top accent strokes (#0D9488, #0284C7, #10B981, #F59E0B).
"""

import os
from PIL import Image, ImageDraw, ImageFont


WIDTH = 1920
HEIGHT = 1080
SIDEBAR_W = 240
HEADER_H = 110

# MedCare BI Enterprise Color Palette
C_SIDEBAR = "#0F3D3E"
C_SIDEBAR_DIV = "#134E4A"
C_SIDEBAR_PILL = "#0D9488"
C_SIDEBAR_BORDER = "#14B8A6"
C_CANVAS = "#F1F5F9"
C_WHITE = "#FFFFFF"
C_BORDER = "#E2E8F0"
C_SHADOW = "#E2E8F0"
C_TEXT_DARK = "#0F172A"
C_TEXT_TEAL = "#0F3D3E"
C_TEXT_MUTED = "#64748B"
C_TEXT_ICE = "#E2E8F0"
C_TEXT_MINT = "#99F6E4"

ACCENT_TEAL = "#0D9488"
ACCENT_BLUE = "#0284C7"
ACCENT_GREEN = "#10B981"
ACCENT_AMBER = "#F59E0B"

PAGES = [
    ("page1_overview.png", "Executive Overview"),
    ("page2_patients.png", "Patient Analytics"),
    ("page3_departments.png", "Department Analytics"),
    ("page4_doctors.png", "Doctor Analytics"),
    ("page5_revenue.png", "Revenue Analytics"),
    ("page6_admissions.png", "Admissions & Discharges"),
    ("page7_diseases.png", "Disease & Clinical"),
    ("page8_occupancy.png", "Bed Occupancy"),
]


def load_font(size: int, bold: bool = False):
    candidates = (
        ["C:/Windows/Fonts/seguisb.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_rounded_card(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, accent: str, radius: int = 8):
    # Subtle drop shadow
    draw.rounded_rectangle([x + 1, y + 3, x + w + 1, y + h + 3], radius=radius, fill="#E2E8F0")
    # Card surface
    draw.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=C_WHITE, outline=C_BORDER, width=1)
    # 3px top accent stroke
    draw.rounded_rectangle([x + 1, y, x + w - 1, y + 4], radius=2, fill=accent)
    # Square off bottom corners of top accent strip
    draw.rectangle([x + 1, y + 2, x + w - 1, y + 4], fill=accent)


def draw_erp_shell(img: Image.Image, active_idx: int):
    draw = ImageDraw.Draw(img)

    # 1. Canvas Background (#F1F5F9)
    draw.rectangle([0, 0, WIDTH, HEIGHT], fill=C_CANVAS)

    # 2. Left Navigation Sidebar (#0F3D3E, width 240px)
    draw.rectangle([0, 0, SIDEBAR_W, HEIGHT], fill=C_SIDEBAR)
    draw.line([(SIDEBAR_W - 1, 0), (SIDEBAR_W - 1, HEIGHT)], fill="#115E59", width=1)

    # Brand Emblem & Header
    draw.rounded_rectangle([20, 28, 58, 66], radius=8, fill=ACCENT_TEAL)
    # Medical cross inside emblem
    draw.rectangle([36, 36, 42, 58], fill=C_WHITE)
    draw.rectangle([28, 44, 50, 50], fill=C_WHITE)

    f_brand = load_font(20, bold=True)
    f_sub = load_font(12, bold=False)
    f_badge = load_font(11, bold=True)
    f_meta_hdr = load_font(10, bold=True)
    f_meta = load_font(11, bold=False)

    draw.text((70, 26), "MedCare BI", font=f_brand, fill=C_WHITE)
    draw.text((70, 52), "Hospital Analytics", font=f_sub, fill=C_TEXT_MINT)
    draw.line([(16, HEADER_H - 1), (SIDEBAR_W - 16, HEADER_H - 1)], fill=C_SIDEBAR_DIV, width=1)

    # 8 Navigation Button Slots (crisp Segoe UI labels + clickable Power BI actionButton overlay)
    f_nav = load_font(14, bold=True)
    f_nav_reg = load_font(14, bold=False)
    for idx, (_fname, nav_label) in enumerate(PAGES):
        ny = 130 + idx * 60
        nx, nw, nh = 14, 212, 50
        if idx == active_idx:
            draw.rounded_rectangle([nx, ny, nx + nw, ny + nh], radius=8, fill=C_SIDEBAR_PILL, outline=C_SIDEBAR_BORDER, width=1)
            # Active left indicator bar
            draw.rounded_rectangle([nx, ny + 8, nx + 4, ny + nh - 8], radius=2, fill=C_WHITE)
            badge_bg = "#0F3D3E"
            badge_fg = C_WHITE
            lbl_fg = C_WHITE
            lbl_font = f_nav
        else:
            draw.rounded_rectangle([nx, ny, nx + nw, ny + nh], radius=8, fill="#124748")
            badge_bg = "#0D9488"
            badge_fg = C_WHITE
            lbl_fg = C_TEXT_ICE
            lbl_font = f_nav_reg

        # Page index pill inside button left margin + full readable page name
        draw.rounded_rectangle([nx + 10, ny + 13, nx + 34, ny + 37], radius=5, fill=badge_bg)
        draw.text((nx + 15, ny + 18), f"0{idx + 1}", font=f_badge, fill=badge_fg)
        draw.text((nx + 42, ny + 16), nav_label, font=lbl_font, fill=lbl_fg)

    # Sidebar Footer Metadata
    draw.line([(16, 922), (SIDEBAR_W - 16, 922)], fill=C_SIDEBAR_DIV, width=1)
    draw.rounded_rectangle([16, 938, SIDEBAR_W - 16, 1058], radius=8, fill=C_SIDEBAR_DIV, outline="#1D5E5C", width=1)
    draw.text((28, 950), "ENTERPRISE DATA MODEL", font=f_meta_hdr, fill="#5EEAD4")
    draw.text((28, 972), "Snapshot: 08 Dec 2026", font=f_meta, fill=C_TEXT_ICE)
    draw.text((28, 994), "651 Patients | 1,200 Visits", font=f_meta, fill="#CBD5E1")
    draw.text((28, 1016), "120 Beds | ₹6.34 Cr Rev", font=f_meta, fill="#CBD5E1")
    draw.text((28, 1038), "Admin: MedCare ERP BI", font=f_meta, fill=C_TEXT_MINT)

    # 3. Top Header & Global Slicer Bar (Height 110px)
    draw.rectangle([SIDEBAR_W, 0, WIDTH, HEADER_H], fill=C_WHITE)
    draw.line([(SIDEBAR_W, HEADER_H - 1), (WIDTH, HEADER_H - 1)], fill=C_BORDER, width=1)
    # Left Title Vertical Accent Strip
    draw.rounded_rectangle([260, 24, 265, 86], radius=2, fill=ACCENT_TEAL)

    # Global Slicer Container Frames (6 slicers + Reset button)
    slicer_specs = [
        (760, 12, 210, 86),   # Date Range
        (980, 12, 125, 86),   # Gender
        (1115, 12, 155, 86),  # Age Group
        (1280, 12, 165, 86),  # Department
        (1455, 12, 165, 86),  # Doctor
        (1630, 12, 155, 86),  # Disease
    ]
    for sx, sy, sw, sh in slicer_specs:
        draw.rounded_rectangle([sx, sy, sx + sw, sy + sh], radius=6, fill="#F8FAFC", outline=C_BORDER, width=1)
        draw.rectangle([sx + 1, sy, sx + sw - 1, sy + 2], fill=ACCENT_TEAL)

    # Reset All Filters Button Frame & Crisp Label
    draw.rounded_rectangle([1795, 18, 1900, 92], radius=6, fill="#0F3D3E", outline=ACCENT_TEAL, width=1)
    f_rst = load_font(12, bold=True)
    draw.text((1811, 47), "Reset Filters", font=f_rst, fill=C_WHITE)


def get_page_card_specs(page_idx: int) -> list[tuple[int, int, int, int, str]]:
    """Return list of (x, y, w, h, accent_color) card frames for each page.
    Main content grid: x = 256..1904 (total width = 1648px) with 16px gutters.
    """
    accents_4 = [ACCENT_TEAL, ACCENT_BLUE, ACCENT_GREEN, ACCENT_AMBER]
    if page_idx == 0:
        # Page 1: Executive Overview (2 rows KPIs + Smart Narrative Banner + Row 3 65/35 + Row 4 50/50)
        cards = []
        for i in range(4):
            cards.append((256 + i * 416, 120, 400, 116, accents_4[i]))
        accents_r2 = [ACCENT_BLUE, ACCENT_TEAL, ACCENT_AMBER, ACCENT_GREEN]
        for i in range(4):
            cards.append((256 + i * 416, 248, 400, 116, accents_r2[i]))
        cards.append((256, 376, 1648, 54, ACCENT_TEAL))
        cards.append((256, 442, 1064, 298, ACCENT_TEAL))
        cards.append((1336, 442, 568, 298, ACCENT_BLUE))
        cards.append((256, 752, 816, 310, ACCENT_GREEN))
        cards.append((1088, 752, 816, 310, ACCENT_AMBER))
        return cards

    if page_idx in (2, 3):
        # Pages 3 & 4 keep standard 4 KPI row + 2 content rows
        cards = [(256 + i * 416, 124, 400, 126, accents_4[i]) for i in range(4)]
        if page_idx == 2:
            cards.extend([
                (256, 266, 1648, 402, ACCENT_TEAL),
                (256, 684, 816, 378, ACCENT_BLUE),
                (1088, 684, 816, 378, ACCENT_GREEN),
            ])
        else:
            cards.extend([
                (256, 266, 816, 402, ACCENT_TEAL),
                (1088, 266, 816, 402, ACCENT_BLUE),
                (256, 684, 1648, 378, ACCENT_GREEN),
            ])
        return cards

    # Pages 2, 5, 6, 7, 8 use compact Row 1 KPIs + Banner/What-If Row
    cards = [(256 + i * 416, 120, 400, 116, accents_4[i]) for i in range(4)]

    if page_idx == 1:
        # Page 2: Patient Analytics (Narrative + Row 2 3 cards + Row 3 50/50)
        cards.append((256, 248, 1648, 50, ACCENT_TEAL))
        cards.extend([
            (256, 310, 640, 356, ACCENT_TEAL),
            (912, 310, 464, 356, ACCENT_BLUE),
            (1392, 310, 512, 356, ACCENT_GREEN),
            (256, 678, 816, 384, ACCENT_AMBER),
            (1088, 678, 816, 384, ACCENT_TEAL),
        ])
    elif page_idx == 4:
        # Page 5: Revenue Analytics (Narrative + Peak Month + Projected Rev + What-If Cost Slider + Row 2 + Row 3)
        cards.extend([
            (256, 248, 716, 64, ACCENT_TEAL),
            (988, 248, 200, 64, ACCENT_BLUE),
            (1204, 248, 200, 64, ACCENT_GREEN),
            (1420, 248, 484, 64, ACCENT_AMBER),
            (256, 324, 984, 352, ACCENT_TEAL),
            (1256, 324, 648, 352, ACCENT_BLUE),
            (256, 688, 664, 374, ACCENT_GREEN),
            (936, 688, 968, 374, ACCENT_AMBER),
        ])
    elif page_idx == 5:
        # Page 6: Admission & Discharge Analytics (Operations Summary + Peak Weekday + Wkdy/Wknd + Daily Avg + Row 2 + Row 3)
        cards.extend([
            (256, 248, 880, 50, ACCENT_TEAL),
            (1152, 248, 240, 50, ACCENT_BLUE),
            (1408, 248, 276, 50, ACCENT_GREEN),
            (1700, 248, 204, 50, ACCENT_AMBER),
            (256, 310, 984, 356, ACCENT_TEAL),
            (1256, 310, 648, 356, ACCENT_BLUE),
            (256, 678, 1064, 384, ACCENT_GREEN),
            (1336, 678, 568, 384, ACCENT_AMBER),
        ])
    elif page_idx == 6:
        # Page 7: Disease & Clinical Analytics (Narrative Banner + 2x2 grid)
        cards.append((256, 248, 1648, 50, ACCENT_TEAL))
        cards.extend([
            (256, 310, 816, 356, ACCENT_TEAL),
            (1088, 310, 816, 356, ACCENT_BLUE),
            (256, 678, 816, 384, ACCENT_GREEN),
            (1088, 678, 816, 384, ACCENT_AMBER),
        ])
    elif page_idx == 7:
        # Page 8: Bed Occupancy & Capacity Planning (Narrative + Simulated Occ + What-If Beds Slider + Row 2 + Row 3)
        cards.extend([
            (256, 248, 916, 64, ACCENT_TEAL),
            (1188, 248, 200, 64, ACCENT_BLUE),
            (1404, 248, 500, 64, ACCENT_AMBER),
            (256, 324, 664, 352, ACCENT_TEAL),
            (936, 324, 968, 352, ACCENT_BLUE),
            (256, 688, 1648, 374, ACCENT_AMBER),
        ])
    return cards


def generate_tooltip_background(out_dir: str, reg_dir: str) -> str:
    """Generate crisp 440x280 Report Page Tooltip background."""
    tw, th = 440, 280
    img = Image.new("RGB", (tw, th), C_CANVAS)
    draw = ImageDraw.Draw(img)
    # Outer border
    draw.rectangle([0, 0, tw - 1, th - 1], outline=C_BORDER, width=1)
    # Deep Petrol Teal header banner
    draw.rectangle([0, 0, tw, 46], fill=C_SIDEBAR)
    draw.rectangle([0, 46, tw, 49], fill=ACCENT_TEAL)
    # Two balanced rows of KPI cards + wide bottom clinical card
    draw_rounded_card(draw, 10, 56, 206, 66, ACCENT_TEAL, radius=6)
    draw_rounded_card(draw, 224, 56, 206, 66, ACCENT_BLUE, radius=6)
    draw_rounded_card(draw, 10, 128, 206, 66, ACCENT_GREEN, radius=6)
    draw_rounded_card(draw, 224, 128, 206, 66, ACCENT_AMBER, radius=6)
    draw_rounded_card(draw, 10, 200, 420, 70, ACCENT_TEAL, radius=6)
    fname = "tooltip_bg.png"
    img.save(os.path.join(out_dir, fname), format="PNG", optimize=True)
    img.save(os.path.join(reg_dir, fname), format="PNG", optimize=True)
    print(f"Generated {fname} ({tw}x{th}) -> backgrounds/ & RegisteredResources/")
    return os.path.join(out_dir, fname)


def generate_drillthrough_background(out_dir: str, reg_dir: str) -> str:
    """Generate 1920x1080 Drill-Through Clinical Case Audit background."""
    img = Image.new("RGB", (WIDTH, HEIGHT), C_CANVAS)
    draw = ImageDraw.Draw(img)

    # Sidebar shell without 8-page rail (dedicated Drill-Through Rail)
    draw.rectangle([0, 0, SIDEBAR_W, HEIGHT], fill=C_SIDEBAR)
    draw.line([(SIDEBAR_W - 1, 0), (SIDEBAR_W - 1, HEIGHT)], fill="#115E59", width=1)
    draw.rounded_rectangle([20, 28, 58, 66], radius=8, fill=ACCENT_TEAL)
    draw.rectangle([36, 36, 42, 58], fill=C_WHITE)
    draw.rectangle([28, 44, 50, 50], fill=C_WHITE)

    f_brand = load_font(20, bold=True)
    f_sub = load_font(12, bold=False)
    f_hdr = load_font(11, bold=True)
    f_meta = load_font(11, bold=False)
    draw.text((70, 26), "MedCare BI", font=f_brand, fill=C_WHITE)
    draw.text((70, 52), "Drill-Through Audit", font=f_sub, fill=C_TEXT_MINT)
    draw.line([(16, HEADER_H - 1), (SIDEBAR_W - 16, HEADER_H - 1)], fill=C_SIDEBAR_DIV, width=1)

    # Back button slot
    draw.rounded_rectangle([16, 130, 224, 180], radius=8, fill=C_SIDEBAR_PILL, outline=C_SIDEBAR_BORDER, width=1)
    draw.rounded_rectangle([16, 198, 224, 340], radius=8, fill=C_SIDEBAR_DIV, outline="#1D5E5C", width=1)
    draw.text((28, 212), "ACTIVE DRILL CONTEXT", font=f_hdr, fill="#5EEAD4")
    draw.text((28, 238), "Filtered automatically by", font=f_meta, fill=C_TEXT_ICE)
    draw.text((28, 258), "Department, Doctor, or", font=f_meta, fill=C_TEXT_ICE)
    draw.text((28, 278), "Disease selection.", font=f_meta, fill=C_TEXT_ICE)
    draw.text((28, 306), "Click Back to return.", font=f_meta, fill=C_TEXT_MINT)

    # Footer box
    draw.rounded_rectangle([16, 938, SIDEBAR_W - 16, 1058], radius=8, fill=C_SIDEBAR_DIV, outline="#1D5E5C", width=1)
    draw.text((28, 954), "ENTERPRISE AUDIT VIEW", font=f_hdr, fill="#5EEAD4")
    draw.text((28, 980), "Patient-Level Traceability", font=f_meta, fill=C_TEXT_ICE)
    draw.text((28, 1004), "Source: hospital_dataset", font=f_meta, fill="#CBD5E1")
    draw.text((28, 1028), "MedCare ERP BI Suite", font=f_meta, fill=C_TEXT_MINT)

    # Top Header Bar
    draw.rectangle([SIDEBAR_W, 0, WIDTH, HEADER_H], fill=C_WHITE)
    draw.line([(SIDEBAR_W, HEADER_H - 1), (WIDTH, HEADER_H - 1)], fill=C_BORDER, width=1)
    draw.rounded_rectangle([260, 24, 265, 86], radius=2, fill=ACCENT_TEAL)

    # 4 KPI Cards + Full-Width Clinical Cases Table Frame
    accents_4 = [ACCENT_TEAL, ACCENT_BLUE, ACCENT_GREEN, ACCENT_AMBER]
    for i in range(4):
        draw_rounded_card(draw, 256 + i * 416, 124, 400, 126, accents_4[i])
    draw_rounded_card(draw, 256, 266, 1648, 796, ACCENT_TEAL)

    fname = "drillthrough_bg.png"
    img.save(os.path.join(out_dir, fname), format="PNG", optimize=True)
    img.save(os.path.join(reg_dir, fname), format="PNG", optimize=True)
    print(f"Generated {fname} ({WIDTH}x{HEIGHT}) -> backgrounds/ & RegisteredResources/")
    return os.path.join(out_dir, fname)


def generate_all_backgrounds():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "backgrounds")
    reg_dir = os.path.join(base_dir, "MedCare_BI_Enterprise.Report", "StaticResources", "RegisteredResources")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(reg_dir, exist_ok=True)

    generated = []
    for idx, (filename, _label) in enumerate(PAGES):
        img = Image.new("RGB", (WIDTH, HEIGHT), C_CANVAS)
        draw_erp_shell(img, idx)
        draw = ImageDraw.Draw(img)
        for cx, cy, cw, ch, accent in get_page_card_specs(idx):
            draw_rounded_card(draw, cx, cy, cw, ch, accent)

        out_path = os.path.join(out_dir, filename)
        reg_path = os.path.join(reg_dir, filename)
        img.save(out_path, format="PNG", optimize=True)
        img.save(reg_path, format="PNG", optimize=True)
        generated.append(out_path)
        print(f"Generated {filename} ({WIDTH}x{HEIGHT}) -> backgrounds/ & RegisteredResources/")

    generated.append(generate_tooltip_background(out_dir, reg_dir))
    generated.append(generate_drillthrough_background(out_dir, reg_dir))
    return generated


if __name__ == "__main__":
    generate_all_backgrounds()
