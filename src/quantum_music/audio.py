"""Synthèse audio des mélodies (fichiers WAV, 44 100 Hz).

Responsable : Thomas.
"""

from collections.abc import Sequence
from pathlib import Path

import numpy as np


def synthesize(notes: Sequence[str], note_duration: float = 0.5) -> np.ndarray:
    """Signal audio de la mélodie : une sinusoïde par note, avec attaque et extinction courtes."""
    raise NotImplementedError


def save_wav(signal: np.ndarray, path: str | Path) -> None:
    """Écrit le signal dans un fichier WAV."""
    raise NotImplementedError
