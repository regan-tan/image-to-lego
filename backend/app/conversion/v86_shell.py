"""Physical shell masks and bounded, layer-local support planning for offline V8.6."""

from dataclasses import dataclass
from math import ceil, isfinite

import numpy as np

from app.conversion.geometry_first_v8 import CELL_MM, CellClass, SourceVolume

DEFAULT_SHELL_MM = 8.0
# The erosion makes one full-array pass per cell radius on each axis.
MAX_SHELL_MM = 32.0
NEIGHBORS = ((-1, 0), (1, 0), (0, -1), (0, 1))


@dataclass(frozen=True, slots=True)
class ShellPlan:
    shell: np.ndarray
    reinforcement: np.ndarray
    hollow: np.ndarray
    unreachable_shell: np.ndarray
    radii_cells: tuple[int, ...]


def plan_shell(volume: SourceVolume, thickness_mm: float) -> ShellPlan:
    """Erode an evidence-gated volume, then route shell support toward the ground."""
    if not isfinite(thickness_mm) or not 0 < thickness_mm <= MAX_SHELL_MM:
        raise ValueError(f"Shell thickness must be positive and at most {MAX_SHELL_MM:g} mm.")
    solid = volume.target
    trusted = volume.classes == CellClass.INTERIOR
    if volume.unanimous_interior is not None:
        trusted |= (volume.classes == CellClass.INFERRED) & volume.unanimous_interior
    # A rectangular physical neighborhood is conservative at corners and diagonals.
    # Zero padding treats the grid boundary as exterior, including the source plane.
    interior = solid & trusted & ~volume.observed_surface
    radii = tuple(ceil(thickness_mm / pitch) for pitch in CELL_MM)
    for axis, radius in enumerate(radii):
        line = np.moveaxis(interior, axis, 0)
        padded = np.pad(line, ((radius, radius), (0, 0), (0, 0)))
        for start in range(2 * radius + 1):
            line &= padded[start : start + len(line)]
    shell = solid & ~interior
    required, reachable = _route_support(solid, shell)
    reinforcement = required & interior
    return ShellPlan(shell, reinforcement, interior & ~reinforcement, shell & ~reachable, radii)


def _route_support(solid: np.ndarray, shell: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    width, depth, height = solid.shape
    reachable = np.zeros_like(solid)
    reachable[:, :, 0] = solid[:, :, 0]
    for z in range(1, height):
        layer = solid[:, :, z]
        direct = layer & reachable[:, :, z - 1]
        across = direct.copy()
        across[1:, :] |= direct[:-1, :]
        across[:-1, :] |= direct[1:, :]
        across[:, 1:] |= direct[:, :-1]
        across[:, :-1] |= direct[:, 1:]
        reachable[:, :, z] = layer & across

    required = shell.copy()
    for z in range(height - 1, 0, -1):
        current = required[:, :, z]
        lower = required[:, :, z - 1]
        eligible = reachable[:, :, z - 1]
        paired = np.zeros((width, depth), dtype=bool)
        for x, y in np.argwhere(current & reachable[:, :, z] & ~(lower & eligible)).tolist():
            if paired[x, y] or (lower[x, y] and eligible[x, y]):
                continue
            firm, new = [], []
            for dx, dy in NEIGHBORS:
                nx, ny = x + dx, y + dy
                if (
                    0 <= nx < width
                    and 0 <= ny < depth
                    and solid[nx, ny, z]
                    and eligible[nx, ny]
                    and not paired[nx, ny]
                ):
                    if lower[nx, ny]:
                        firm.append((nx, ny))
                    elif current[nx, ny] or not eligible[x, y]:
                        new.append((nx, ny))
            # A bridge serves two adjacent required cells from one descending bond.
            # Otherwise extend a vertical path. Never route through protected cells.
            anchors = firm or new
            if anchors:
                nx, ny = anchors[0]
                current[nx, ny] = lower[nx, ny] = True
                paired[x, y] = paired[nx, ny] = True
            elif eligible[x, y]:
                lower[x, y] = True
    return required, reachable
