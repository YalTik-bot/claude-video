"""
Opponent tracking: who you can face next and who you already faced.
In TFT you cannot face the same opponent two rounds in a row (with some exceptions).
"""

from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Opponent:
    name: str
    estimated_strength: float = 500.0
    times_faced: int = 0
    last_faced_round: int = -99
    wins_against: int = 0
    losses_against: int = 0


class OpponentTracker:
    def __init__(self):
        self.opponents: dict[str, Opponent] = {}
        self.current_round: int = 0
        self._eliminated: set[str] = set()

    def add_opponent(self, name: str, strength: float = 500.0):
        if name not in self.opponents:
            self.opponents[name] = Opponent(name=name, estimated_strength=strength)

    def record_fight(self, name: str, won: bool):
        if name not in self.opponents:
            self.add_opponent(name)
        opp = self.opponents[name]
        opp.times_faced += 1
        opp.last_faced_round = self.current_round
        if won:
            opp.wins_against += 1
        else:
            opp.losses_against += 1

    def eliminate(self, name: str):
        self._eliminated.add(name)

    def advance_round(self):
        self.current_round += 1

    def can_face(self, name: str) -> bool:
        if name in self._eliminated:
            return False
        opp = self.opponents.get(name)
        if opp is None:
            return True
        return self.current_round - opp.last_faced_round > 1

    def possible_opponents(self) -> list[Opponent]:
        return [o for o in self.opponents.values()
                if o.name not in self._eliminated and self.can_face(o.name)]

    def impossible_opponents(self) -> list[Opponent]:
        return [o for o in self.opponents.values()
                if o.name not in self._eliminated and not self.can_face(o.name)]

    def alive_opponents(self) -> list[Opponent]:
        return [o for o in self.opponents.values()
                if o.name not in self._eliminated]
