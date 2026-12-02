"""
Board state management and strength calculation.
Tracks units on the board, active synergies, and computes
a composite strength score.
"""

from __future__ import annotations
import json
from pathlib import Path
from dataclasses import dataclass, field

_DATA = Path(__file__).parent / "data"


def _load_json(name: str):
    with open(_DATA / name) as f:
        return json.load(f)


@dataclass
class Unit:
    name: str
    cost: int
    traits: list[str]
    star: int = 1
    items: list[str] = field(default_factory=list)
    position: tuple[int, int] | None = None


class Board:
    def __init__(self):
        self.units: list[Unit] = []
        self.level: int = 1
        self.gold: int = 0
        self.stage: str = "1-1"
        self._champ_data: dict = _load_json("champions.json")
        self._trait_data: dict = _load_json("traits.json")
        self._saved_boards: list[dict] = []

    @property
    def max_units(self) -> int:
        return self.level

    def add_unit(self, name: str, star: int = 1, items: list[str] | None = None,
                 position: tuple[int, int] | None = None) -> bool:
        if len(self.units) >= self.max_units:
            return False
        info = self._champ_data.get(name)
        if info is None:
            return False
        unit = Unit(
            name=name, cost=info["cost"], traits=info["traits"],
            star=star, items=items or [], position=position,
        )
        self.units.append(unit)
        return True

    def remove_unit(self, name: str) -> bool:
        for i, u in enumerate(self.units):
            if u.name == name:
                self.units.pop(i)
                return True
        return False

    def swap_unit(self, old_name: str, new_name: str) -> bool:
        for i, u in enumerate(self.units):
            if u.name == old_name:
                info = self._champ_data.get(new_name)
                if info is None:
                    return False
                self.units[i] = Unit(
                    name=new_name, cost=info["cost"], traits=info["traits"],
                    star=u.star, items=[], position=u.position,
                )
                return True
        return False

    def has_unit(self, name: str) -> bool:
        return any(u.name == name for u in self.units)

    def unit_names(self) -> list[str]:
        return [u.name for u in self.units]

    def active_traits(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for u in self.units:
            for t in u.traits:
                counts[t] = counts.get(t, 0) + 1
        return counts

    def active_synergies(self) -> dict[str, tuple[int, int]]:
        counts = self.active_traits()
        result: dict[str, tuple[int, int]] = {}
        for trait, count in counts.items():
            info = self._trait_data.get(trait)
            if info is None:
                continue
            bp = info["breakpoints"]
            active_bp = 0
            for b in bp:
                if count >= b:
                    active_bp = b
            if active_bp > 0:
                result[trait] = (count, active_bp)
        return result

    def strength(self) -> float:
        score = 0.0
        for u in self.units:
            base = u.cost * 100
            star_mult = {1: 1.0, 2: 1.8, 3: 3.0}.get(u.star, 1.0)
            item_bonus = len(u.items) * 40
            score += base * star_mult + item_bonus

        synergies = self.active_synergies()
        for trait, (count, bp) in synergies.items():
            info = self._trait_data.get(trait, {})
            bps = info.get("breakpoints", [])
            bp_index = bps.index(bp) if bp in bps else 0
            syn_bonus = (bp_index + 1) * 80
            score += syn_bonus

        score += len(self.units) * 30
        return score

    def strength_percent(self) -> float:
        raw = self.strength()
        max_theoretical = self.level * 500 + 1500
        return min(100.0, (raw / max_theoretical) * 100)

    def evaluate_swap(self, old_name: str, new_name: str) -> float:
        current = self.strength()
        saved = [(u.name, u.star, u.items[:], u.position) for u in self.units]
        self.swap_unit(old_name, new_name)
        new_str = self.strength()
        self.units.clear()
        for name, star, items, pos in saved:
            self.add_unit(name, star, items, pos)
        return new_str - current

    def evaluate_add(self, name: str) -> float:
        current = self.strength()
        info = self._champ_data.get(name)
        if info is None:
            return 0
        saved = [(u.name, u.star, u.items[:], u.position) for u in self.units]
        saved_level = self.level
        self.level = max(self.level, len(self.units) + 1)
        self.add_unit(name)
        new_str = self.strength()
        self.units.clear()
        self.level = saved_level
        for n, star, items, pos in saved:
            self.add_unit(n, star, items, pos)
        return new_str - current

    def best_swap_suggestion(self) -> tuple[str, str, float] | None:
        best = None
        for unit in self.units:
            for name, info in self._champ_data.items():
                if self.has_unit(name):
                    continue
                delta = self.evaluate_swap(unit.name, name)
                if delta > 0 and (best is None or delta > best[2]):
                    best = (unit.name, name, delta)
        return best

    def best_add_suggestion(self) -> tuple[str, float] | None:
        if len(self.units) >= self.max_units:
            return None
        best = None
        for name in self._champ_data:
            if self.has_unit(name):
                continue
            delta = self.evaluate_add(name)
            if delta > 0 and (best is None or delta > best[1]):
                best = (name, delta)
        return best

    def save_board(self, label: str = ""):
        snapshot = {
            "label": label or f"Board #{len(self._saved_boards) + 1}",
            "units": [
                {"name": u.name, "star": u.star, "items": u.items[:],
                 "position": u.position}
                for u in self.units
            ],
        }
        self._saved_boards.append(snapshot)

    def load_board(self, index: int) -> bool:
        if index < 0 or index >= len(self._saved_boards):
            return False
        snap = self._saved_boards[index]
        self.units.clear()
        self.level = max(self.level, len(snap["units"]))
        for entry in snap["units"]:
            self.add_unit(entry["name"], entry["star"], entry["items"],
                          tuple(entry["position"]) if entry["position"] else None)
        return True

    def saved_boards(self) -> list[dict]:
        return self._saved_boards
