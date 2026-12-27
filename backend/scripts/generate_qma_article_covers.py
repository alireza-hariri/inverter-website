"""Generate one distinct technical cover per QMA elevator-drive fault article.

Run from anywhere with the backend virtualenv's Python:

    python scripts/generate_qma_article_covers.py

The images are written to frontend/public/articles and referenced by
apps/common/management/commands/article_image_manifest.json.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2] / "frontend" / "public" / "articles"
S = 2  # supersampling for smooth lines
W, H = 1344 * S, 756 * S

FONTS = Path("C:/Windows/Fonts")
BOLD = FONTS / "arialbd.ttf"
BLACK = FONTS / "ariblk.ttf"
REGULAR = FONTS / "arial.ttf"

# slug, fault code, English title, diagram kind, accent colour
COVERS = [
    ("qma-drive-brake-error-be", "BE", "BRAKE ERROR", "brake", "#ffb020"),
    ("qma-drive-communication-error-ce", "CE", "COMMUNICATION ERROR", "comm", "#35d6e8"),
    ("qma-drive-encoder-error", "EN", "ENCODER ERROR", "encoder", "#6ee7a8"),
    ("qma-drive-ground-fault-ef", "EF", "GROUND / EARTH FAULT", "earth", "#ff7b7b"),
    ("qma-drive-overcurrent-oc", "OC", "OVERCURRENT", "current", "#ff9f43"),
    ("qma-drive-overheating-oh", "OH", "OVERHEATING", "heat", "#ff77c8"),
    ("qma-drive-speed-deviation-sd", "SD", "SPEED DEVIATION", "speed", "#78aaff"),
    ("qma-drive-undervoltage-uv", "UV", "UNDERVOLTAGE", "under", "#b79cff"),
    ("qma-drive-overvoltage-ov", "OV", "OVERVOLTAGE", "over", "#57e0c8"),
    ("qma-drive-phase-loss-pl", "PL", "PHASE LOSS", "phase", "#c7e04a"),
]


def font(path, size):
    return ImageFont.truetype(str(path), size * S)


def line(d, pts, color, width=4):
    d.line([(x * S, y * S) for x, y in pts], fill=color, width=width * S, joint="curve")


def ellipse(d, box, color, width=4, fill=None):
    d.ellipse([v * S for v in box], outline=color, width=width * S, fill=fill)


def rect(d, box, color, width=4, fill=None, radius=0):
    b = [v * S for v in box]
    if radius:
        d.rounded_rectangle(b, radius=radius * S, outline=color, width=width * S, fill=fill)
    else:
        d.rectangle(b, outline=color, width=width * S, fill=fill)


def text(d, xy, s, f, color):
    d.text((xy[0] * S, xy[1] * S), s, font=f, fill=color)


def diagram(d, kind, accent):
    """A different, symbol-based illustration for every fault code."""
    dim = "#5b6f95"
    if kind == "brake":
        ellipse(d, (760, 200, 1020, 460), accent, 6)
        ellipse(d, (826, 266, 954, 394), dim, 4)
        rect(d, (1030, 250, 1160, 410), accent, 5, radius=8)
        line(d, [(1020, 280), (1030, 280), (1030, 380), (1020, 380)], accent, 6)
        for x in (760, 1020):
            line(d, [(x, 180), (x, 150)], dim, 4)
        line(d, [(890, 200), (890, 130)], dim, 4)
        ellipse(d, (868, 108, 912, 152), accent, 4)
    elif kind == "comm":
        rect(d, (720, 230, 900, 430), accent, 5, radius=10)
        rect(d, (1020, 230, 1200, 430), accent, 5, radius=10)
        text(d, (760, 320), "DRIVE", font(REGULAR, 28), accent)
        text(d, (1050, 320), "CTRL", font(REGULAR, 28), accent)
        line(d, [(900, 330), (1020, 330)], dim, 6)
        for x in (930, 970, 1010):
            ellipse(d, (x, 318, x + 14, 342), accent, 3, fill=accent)
    elif kind == "encoder":
        ellipse(d, (770, 210, 1030, 470), dim, 6)
        ellipse(d, (835, 275, 965, 405), accent, 5)
        for i in range(16):
            import math

            a = i * 3.14159 / 8
            x1 = 900 + 70 * math.cos(a)
            y1 = 340 + 70 * math.sin(a)
            x2 = 900 + 92 * math.cos(a)
            y2 = 340 + 92 * math.sin(a)
            line(d, [(x1, y1), (x2, y2)], accent, 3)
        line(d, [(900, 340), (900, 180)], accent, 5)
        line(d, [(770, 500), (1030, 500)], dim, 3)
        for i in range(8):
            x = 780 + i * 34
            line(d, [(x, 500 - (25 if i % 2 else -25)), (x + 16, 500)], accent, 3)
    elif kind == "earth":
        rect(d, (780, 210, 980, 410), accent, 5, radius=10)
        line(d, [(880, 410), (880, 500)], accent, 5)
        line(d, [(810, 500), (950, 500)], accent, 6)
        line(d, [(835, 520), (925, 520)], accent, 5)
        line(d, [(860, 540), (900, 540)], accent, 4)
        line(d, [(1010, 230), (1170, 230)], dim, 3)
        line(d, [(1040, 250), (1180, 250)], dim, 3)
        ellipse(d, (1080, 300, 1160, 380), accent, 4)
    elif kind == "current":
        pts = [(740 + i * 16, 330 + (160 if i % 4 < 2 else -160)) for i in range(28)]
        line(d, pts, dim, 5)
        line(d, [(980, 170), (1000, 330), (1020, 170)], accent, 6)
        line(d, [(1000, 330), (1040, 500)], accent, 5)
        ellipse(d, (950, 280, 1050, 380), accent, 5)
        rect(d, (1090, 300, 1190, 400), dim, 4, radius=8)
        text(d, (1108, 340), "A", font(BOLD, 34), accent)
    elif kind == "heat":
        for i in range(7):
            x = 770 + i * 52
            line(d, [(x, 210), (x, 470)], accent if i % 2 == 0 else dim, 7)
        rect(d, (1090, 210, 1150, 420), dim, 4, radius=24)
        ellipse(d, (1082, 400, 1158, 476), accent, 5, fill=accent)
        line(d, [(1120, 240), (1120, 420)], accent, 6)
    elif kind == "speed":
        ellipse(d, (750, 180, 1150, 580), dim, 6)
        for i, a in enumerate((-2.4, -1.6, -0.8, 0, 0.8, 1.6, 2.4)):
            import math

            x1 = 950 + 150 * math.sin(a)
            y1 = 380 - 150 * math.cos(a)
            x2 = 950 + 180 * math.sin(a)
            y2 = 380 - 180 * math.cos(a)
            line(d, [(x1, y1), (x2, y2)], accent, 4)
        line(d, [(950, 380), (1070, 250)], accent, 7)
        ellipse(d, (932, 362, 968, 398), accent, 4, fill=accent)
        line(d, [(680, 500), (700, 480), (720, 500)], dim, 4)
    elif kind == "under":
        rect(d, (800, 230, 1100, 350), accent, 5, radius=8)
        rect(d, (830, 380, 1070, 430), dim, 4, radius=6)
        line(d, [(950, 440), (950, 540)], accent, 6)
        line(d, [(900, 500), (950, 550), (1000, 500)], accent, 6)
        text(d, (870, 265), "DC BUS", font(BOLD, 34), accent)
    elif kind == "over":
        rect(d, (800, 300, 1100, 400), accent, 5, radius=8)
        line(d, [(820, 300), (820, 250), (860, 250), (860, 300)], dim, 4)
        line(d, [(1060, 300), (1060, 250), (1020, 250), (1020, 300)], dim, 4)
        line(d, [(950, 280), (950, 140), (930, 190), (970, 190), (950, 140)], accent, 6)
        text(d, (870, 430), "DC BUS", font(BOLD, 34), accent)
    elif kind == "phase":
        import math

        for phase, (yy, color) in enumerate(((260, accent), (380, accent), (500, dim))):
            pts = []
            for i in range(50):
                x = 730 + i * 10
                y = yy - 45 * math.sin(i * 0.32 + phase * 2.1)
                pts.append((x, y))
            if phase == 2:
                for i in range(0, len(pts), 4):
                    line(d, pts[i : i + 2], color, 5)
            else:
                line(d, pts, color, 5)


def make_cover(slug, code, title, kind, color_hex):
    accent = tuple(int(color_hex[i : i + 2], 16) for i in (1, 3, 5))
    bg = Image.new("RGB", (W, H), "#0b1530")
    d = ImageDraw.Draw(bg)
    for y in range(0, H, 40 * S):
        d.line([(0, y), (W, y)], fill="#12213f", width=S)
    for x in range(0, W, 40 * S):
        d.line([(x, 0), (x, H)], fill="#12213f", width=S)
    line(d, [(80, 96), (80, 660)], accent, 6)

    text(d, (120, 110), "QMA  /  ELEVATOR DRIVE", font(BOLD, 30), "#8b9bbd")
    text(d, (120, 210), code, font(BLACK, 170), accent)
    text(d, (126, 420), title, font(BOLD, 42), "#f2f5fb")
    line(d, [(126, 500), (500, 500)], accent, 5)
    text(d, (126, 530), "FAULT GUIDE  ·  DIAGNOSIS", font(REGULAR, 26), "#8b9bbd")

    diagram(d, kind, accent)

    bg = bg.resize((W // S, H // S), Image.Resampling.LANCZOS)
    out = OUT / f"{slug}-cover.webp"
    bg.save(out, "WEBP", quality=88, method=6)
    print(out.name)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for cover in COVERS:
        make_cover(*cover)
