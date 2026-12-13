"""Reconstruction de la mélodie à partir des mesures, et score.

Responsable : Thomas.
"""

from collections.abc import Sequence


def reconstruct(
    params: Sequence[float], n_positions: int, n_qubits: int, ansatz: str, shots: int
) -> list[str]:
    """Note majoritaire à chaque position, à partir de `shots` mesures par position."""
    raise NotImplementedError


def note_accuracy(target: Sequence[str], reconstructed: Sequence[str]) -> float:
    """Proportion de positions où la note reconstruite est la note cible."""
    raise NotImplementedError
