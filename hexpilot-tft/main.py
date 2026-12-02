"""
HexPilot TFT — main entry point.
Launches the overlay and registers global hotkeys.

Hotkeys:
  F1  — Toggle auto-buy
  F4  — Show/hide comp items window
  F7  — Toggle AI bot
  F8  — Toggle positioning overlay
  F9  — Refresh all (manual)
  Esc — Quit
"""

import sys
import threading

try:
    import keyboard
except ImportError:
    keyboard = None

from overlay import HexPilotOverlay


def main():
    app = HexPilotOverlay()

    if keyboard is not None:
        keyboard.add_hotkey("F1", lambda: app.root.after(0, app.toggle_autobuy))
        keyboard.add_hotkey("F4", lambda: app.root.after(0, app.show_comp_window))
        keyboard.add_hotkey("F7", lambda: app.root.after(0, app.toggle_bot))
        keyboard.add_hotkey("F8", lambda: app.root.after(0, app.toggle_positioning))
        keyboard.add_hotkey("F9", lambda: app.root.after(0, app.refresh_all))
        keyboard.add_hotkey("Esc", lambda: app.root.after(0, app.root.destroy))
    else:
        print("[WARN] 'keyboard' package not installed — hotkeys disabled.")
        print("       Install with: pip install keyboard")

    # Add demo data so the UI isn't empty on first launch
    _add_demo_data(app)

    print("HexPilot TFT running.")
    print("Hotkeys: F1=AutoBuy  F4=Comp  F7=Bot  F8=Pos  F9=Refresh  Esc=Quit")
    app.run()


def _add_demo_data(app: HexPilotOverlay):
    """Pre-populate board with example units so the UI shows content."""
    app.board.level = 6
    app.board.gold = 32
    for name in ["Ziggs", "Lulu", "Kobuko", "Seraphine", "Tristana"]:
        app.board.add_unit(name)

    for name in ["Player 2", "Player 3", "Player 4", "Player 5",
                 "Player 6", "Player 7", "Player 8"]:
        app.tracker.add_opponent(name, strength=450 + hash(name) % 300)
    app.tracker.record_fight("Player 3", won=True)
    app.tracker.advance_round()

    best = app.comp_db.all_comps()
    if best:
        app._apply_comp(best[0])


if __name__ == "__main__":
    main()
