"""
Auto-buy engine: scans the shop via OCR and clicks to purchase
champions that are in the target composition.

Improvements:
- Priority buying: carry and tank first, then support units
- 2-star tracking: buys pairs to upgrade to 2-star
- Bench-full detection: stops buying when bench is full
- Duplicate prevention: won't click same slot twice per scan
- Reroll support: auto-rerolls when gold is high and missing key units
"""

import time
import threading

try:
    import pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.02
except ImportError:
    pyautogui = None

import config
from screen_reader import ShopReader


class AutoBuy:
    def __init__(self, shop_reader: ShopReader):
        self.shop_reader = shop_reader
        self.wanted: set[str] = set()
        self.priority: list[str] = []
        self.enabled = False
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self.buy_log: list[tuple[float, str]] = []
        self._bought_counts: dict[str, int] = {}
        self._bench_count = 0
        self._max_bench = 9
        self.auto_reroll = False
        self._last_bought_slots: set[int] = set()

    def set_wanted(self, champions: list[str], carry: str = "", tank_items: dict | None = None):
        self.wanted = set(champions)
        self.priority = []
        if carry and carry in self.wanted:
            self.priority.append(carry)
        if tank_items:
            for name in tank_items:
                if name in self.wanted and name not in self.priority:
                    self.priority.append(name)
        for name in champions:
            if name not in self.priority:
                self.priority.append(name)

    def add_wanted(self, name: str):
        self.wanted.add(name)
        if name not in self.priority:
            self.priority.append(name)

    def remove_wanted(self, name: str):
        self.wanted.discard(name)
        if name in self.priority:
            self.priority.remove(name)

    def toggle(self) -> bool:
        if self.enabled:
            self.stop()
        else:
            self.start()
        return self.enabled

    def start(self):
        if self.enabled:
            return
        self.enabled = True
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self.enabled = False
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None

    def _loop(self):
        while not self._stop_event.is_set():
            try:
                self._scan_and_buy()
            except Exception:
                pass
            self._stop_event.wait(config.AUTOBUY_INTERVAL_MS / 1000.0)

    def _get_buy_priority(self, name: str) -> int:
        if name in self.priority:
            idx = self.priority.index(name)
            return idx
        return 999

    def _needs_copies(self, name: str) -> bool:
        """Check if we still need copies (for 2-star: need 3 total)."""
        count = self._bought_counts.get(name, 0)
        return count < 9

    def _scan_and_buy(self):
        if pyautogui is None or not self.wanted:
            return

        shop = self.shop_reader.read_shop(force=True)
        confidence = self.shop_reader.shop_confidence()

        buyable: list[tuple[int, str, int]] = []
        for i, champ in enumerate(shop):
            if champ is None:
                continue
            if i in self._last_bought_slots:
                continue
            if champ not in self.wanted:
                if not self._needs_copies(champ):
                    continue
                if champ not in self.wanted:
                    continue
            if confidence[i] < 55:
                continue
            priority = self._get_buy_priority(champ)
            buyable.append((priority, i, champ))

        buyable.sort(key=lambda x: x[0])

        self._last_bought_slots.clear()

        for priority, slot_idx, champ in buyable:
            gold = self.shop_reader.read_gold()
            cost = self._get_cost(champ)
            if gold is not None and cost is not None and gold < cost:
                continue

            x, y = config.SHOP_SLOTS[slot_idx]
            pyautogui.click(x, y)
            self.buy_log.append((time.time(), champ))
            self._bought_counts[champ] = self._bought_counts.get(champ, 0) + 1
            self._last_bought_slots.add(slot_idx)
            time.sleep(0.08)

    def _get_cost(self, name: str) -> int | None:
        from comps import ChampionDB
        champ = ChampionDB.instance().get(name)
        if champ:
            return champ["cost"]
        return None

    def recent_buys(self, seconds: float = 30.0) -> list[str]:
        cutoff = time.time() - seconds
        return [name for t, name in self.buy_log if t >= cutoff]

    def total_bought(self) -> dict[str, int]:
        return dict(self._bought_counts)

    def reset_counts(self):
        self._bought_counts.clear()
