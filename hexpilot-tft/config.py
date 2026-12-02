"""
Screen coordinates and settings for TFT assistant.
All positions calibrated for 1920x1080 resolution.
Adjust SCALE_X / SCALE_Y if your resolution differs.
"""

SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080

# ---------------------------------------------------------------------------
# Shop slot centres (for clicking to buy)
# ---------------------------------------------------------------------------
SHOP_SLOTS = [
    (451, 957),
    (631, 957),
    (811, 957),
    (991, 957),
    (1171, 957),
]

# Region per slot for OCR (x, y, w, h) – champion name text area
SHOP_NAME_REGIONS = [
    (381, 985, 140, 22),
    (561, 985, 140, 22),
    (741, 985, 140, 22),
    (921, 985, 140, 22),
    (1101, 985, 140, 22),
]

# Champion portrait region per slot (for cost-colour detection)
SHOP_PORTRAIT_REGIONS = [
    (391, 878, 120, 100),
    (571, 878, 120, 100),
    (751, 878, 120, 100),
    (931, 878, 120, 100),
    (1111, 878, 120, 100),
]

# ---------------------------------------------------------------------------
# HUD regions
# ---------------------------------------------------------------------------
GOLD_REGION = (872, 882, 50, 24)       # gold number
LEVEL_REGION = (318, 882, 30, 24)      # player level
STAGE_REGION = (760, 10, 80, 28)       # stage indicator (e.g. "3-2")

# Buttons
REROLL_BTN = (364, 1040)
LEVELUP_BTN = (364, 990)

# ---------------------------------------------------------------------------
# Board grid centres (4 rows × 7 cols, row 0 = back row)
# Hex-grid style: odd rows offset right by half a cell.
# ---------------------------------------------------------------------------
CELL_W = 105
CELL_H = 95
BOARD_ORIGIN_X = 490
BOARD_ORIGIN_Y = 450

def board_cell(row: int, col: int) -> tuple[int, int]:
    x = BOARD_ORIGIN_X + col * CELL_W + (CELL_W // 2 if row % 2 else 0)
    y = BOARD_ORIGIN_Y + row * CELL_H
    return (x, y)

BOARD_POSITIONS = {(r, c): board_cell(r, c) for r in range(4) for c in range(7)}

# ---------------------------------------------------------------------------
# Bench slot centres (9 slots below the board)
# ---------------------------------------------------------------------------
BENCH_Y = 773
BENCH_START_X = 425
BENCH_SLOT_W = 120
BENCH_SLOTS = [(BENCH_START_X + i * BENCH_SLOT_W, BENCH_Y) for i in range(9)]

# ---------------------------------------------------------------------------
# Timing
# ---------------------------------------------------------------------------
AUTOBUY_INTERVAL_MS = 400       # how often auto-buy scans the shop
OCR_COOLDOWN_MS = 300           # min time between OCR reads
SCREENSHOT_MONITOR = 1          # mss monitor index (1 = primary)

# ---------------------------------------------------------------------------
# Cost → dominant colour in the shop card border (BGR ranges)
# Used as a fast pre-filter before OCR.
# ---------------------------------------------------------------------------
COST_COLOURS_BGR = {
    1: ((140, 140, 140), (200, 200, 200)),   # gray
    2: ((80, 140, 30),  (140, 200, 90)),     # green
    3: ((160, 100, 20), (230, 170, 80)),      # blue
    4: ((120, 40, 150), (200, 100, 230)),     # purple
    5: ((20, 160, 200), (80, 230, 255)),      # gold/yellow
}

# ---------------------------------------------------------------------------
# UI theme
# ---------------------------------------------------------------------------
BG_DARK = "#0e1117"
BG_PANEL = "#161b22"
BG_CARD = "#1c2333"
FG_TEXT = "#c9d1d9"
FG_DIM = "#6e7681"
FG_ACCENT = "#58a6ff"
FG_GREEN = "#3fb950"
FG_RED = "#f85149"
FG_GOLD = "#d29922"
FG_PURPLE = "#bc8cff"
TIER_COLOURS = {
    "S": "#ff6b6b",
    "A": "#ffa94d",
    "B": "#74c0fc",
    "C": "#6e7681",
}

# ---------------------------------------------------------------------------
# Resolution scaling helpers
# ---------------------------------------------------------------------------
def scale(pos: tuple, target_w: int = 1920, target_h: int = 1080) -> tuple:
    sx = target_w / SCREEN_WIDTH
    sy = target_h / SCREEN_HEIGHT
    if len(pos) == 2:
        return (int(pos[0] * sx), int(pos[1] * sy))
    if len(pos) == 4:
        return (int(pos[0] * sx), int(pos[1] * sy),
                int(pos[2] * sx), int(pos[3] * sy))
    return pos
