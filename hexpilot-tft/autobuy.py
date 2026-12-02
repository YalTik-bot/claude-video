"""
Auto-buy engine: scans the shop via OCR and clicks to purchase
champions that are in the target composition.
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
        self.enabled = False
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self.buy_log: list[tuple[float, str]] = []

    def set_wanted(self, champions: list[str]):
        self.wanted = set(champions)

    def add_wanted(self, name: str):
        self.wanted.add(name)

    def remove_wanted(self, name: str):
        self.wanted.discard(name)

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

    def _scan_and_buy(self):
        if pyautogui is None or not self.wanted:
            return

        shop = self.shop_reader.read_shop(force=True)

        for i, champ in enumerate(shop):
            if champ and champ in self.wanted:
                gold = self.shop_reader.read_gold()
                cost = self._get_cost(champ)
                if gold is not None and cost is not None and gold < cost:
                    continue

                x, y = config.SHOP_SLOTS[i]
                pyautogui.click(x, y)
                self.buy_log.append((time.time(), champ))
                time.sleep(0.05)

    def _get_cost(self, name: str) -> int | None:
        from comps import ChampionDB
        champ = ChampionDB.instance().get(name)
        if champ:
            return champ["cost"]
        return None

    def recent_buys(self, seconds: float = 30.0) -> list[str]:
        cutoff = time.time() - seconds
        return [name for t, name in self.buy_log if t >= cutoff]
