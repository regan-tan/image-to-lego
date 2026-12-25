"""Bounded opt-in candidate checks using the experimental protection contract."""

from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from app.conversion.core import BrickPlacement
from app.conversion.experimental_assembly import (
    HistoricalProtection,
    Work,
    WorkLimit,
    geometry,
    permissions,
)
from app.conversion.packing_v8 import CandidateProtectionLimit
from app.conversion.v83_mechanics import envelope
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, lift


@dataclass
class CandidateProtection:
    allowed: np.ndarray
    cavity: np.ndarray
    protected: frozenset[tuple[int, int, int]] = frozenset()
    work: Work = field(default_factory=Work)
    counts: Counter[str] = field(default_factory=Counter)
    history: HistoricalProtection = field(init=False)

    def __post_init__(self) -> None:
        self.history = HistoricalProtection.create(self.cavity, (), frozenset())
        self.cavity = np.frombuffer(self.history.mask, dtype=bool).reshape(self.history.shape)

    def __call__(self, part: BrickPlacement) -> bool:
        self.counts["attempts"] += 1
        placed = lift(part, FOUNDATION_HEIGHT)
        try:
            self.work.charge("protection queries")
            x, y, z = envelope(part)
            # Every coarse body cell contains body microcells; every top footprint
            # cell contains a stud centre. A cavity in either is a certain conflict.
            self.work.charge(
                "protection queries", (x.stop - x.start) * (y.stop - y.start) * (z.stop - z.start)
            )
            if self.cavity[x, y, z].any():
                self.counts["cavity body"] += 1
                return False
            if z.stop < self.cavity.shape[2]:
                self.work.charge("protection queries", (x.stop - x.start) * (y.stop - y.start))
                if self.cavity[x, y, z.stop].any():
                    self.counts["cavity stud"] += 1
                    return False
            try:
                permissions(
                    placed,
                    geometry(placed),
                    self.allowed,
                    self.protected,
                    self.work,
                    historical=self.history,
                )
            except ValueError as error:
                self.counts[str(error)] += 1
                return False
            self.counts["accepted"] += 1
            return True
        except WorkLimit as error:
            self.counts["work limit"] += 1
            raise CandidateProtectionLimit(str(error)) from error
