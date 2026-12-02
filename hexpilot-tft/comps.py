"""
Comp database, recommendations, and champion lookup.
"""

from __future__ import annotations
import json
from pathlib import Path

_DATA = Path(__file__).parent / "data"


class ChampionDB:
    _inst: ChampionDB | None = None

    def __init__(self):
        with open(_DATA / "champions.json") as f:
            self._data: dict = json.load(f)

    @classmethod
    def instance(cls) -> ChampionDB:
        if cls._inst is None:
            cls._inst = cls()
        return cls._inst

    def get(self, name: str) -> dict | None:
        return self._data.get(name)

    def all_names(self) -> list[str]:
        return list(self._data.keys())

    def by_trait(self, trait: str) -> list[str]:
        return [n for n, d in self._data.items() if trait in d["traits"]]

    def by_cost(self, cost: int) -> list[str]:
        return [n for n, d in self._data.items() if d["cost"] == cost]

    def traits_of(self, name: str) -> list[str]:
        info = self._data.get(name)
        return info["traits"] if info else []

    def cost_of(self, name: str) -> int:
        info = self._data.get(name)
        return info["cost"] if info else 0


class CompDB:
    def __init__(self):
        with open(_DATA / "meta_comps.json") as f:
            self._comps: list[dict] = json.load(f)

    def all_comps(self) -> list[dict]:
        return self._comps

    def by_tier(self, tier: str) -> list[dict]:
        return [c for c in self._comps if c["tier"] == tier]

    def search(self, query: str) -> list[dict]:
        q = query.lower()
        results = []
        for comp in self._comps:
            if q in comp["name"].lower():
                results.append(comp)
                continue
            for unit in comp["units"]:
                if q in unit.lower():
                    results.append(comp)
                    break
        return results

    def best_for_board(self, board_units: list[str]) -> list[tuple[dict, int, list[str]]]:
        scored: list[tuple[dict, int, list[str]]] = []
        board_set = set(board_units)
        for comp in self._comps:
            comp_set = set(comp["units"])
            overlap = board_set & comp_set
            missing = sorted(comp_set - board_set)
            scored.append((comp, len(overlap), missing))
        scored.sort(key=lambda x: (-x[1], x[0].get("avg_place", 9)))
        return scored

    def comp_by_name(self, name: str) -> dict | None:
        for c in self._comps:
            if c["name"] == name:
                return c
        return None


def tier_for_shop(champion_names: list[str | None], board_units: list[str],
                  comp_db: CompDB) -> list[str]:
    """Rate each shop slot S/A/B/C based on how well it fits recommended comps."""
    top_comps = comp_db.best_for_board(board_units)[:3]
    comp_units: set[str] = set()
    for comp, _, _ in top_comps:
        comp_units.update(comp["units"])

    tiers: list[str] = []
    for name in champion_names:
        if name is None:
            tiers.append("C")
        elif name in comp_units and name not in board_units:
            tiers.append("S")
        elif name in comp_units:
            tiers.append("A")
        else:
            champ = ChampionDB.instance().get(name)
            if champ and champ["cost"] >= 4:
                tiers.append("B")
            else:
                tiers.append("C")
    return tiers


def win_probability(my_strength: float, opponent_strength: float) -> float:
    if my_strength + opponent_strength == 0:
        return 50.0
    ratio = my_strength / (my_strength + opponent_strength)
    return round(min(95, max(5, ratio * 100)), 1)
