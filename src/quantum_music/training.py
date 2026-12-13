"""Fonction de coût, gradient, optimiseurs et boucle d'entraînement.

Responsable : Valentine.

Utilise circuits.probabilities. Tant que les circuits ne sont pas prêts, une version
provisoire en NumPy suffit : P(theta) = [cos²(theta/2), sin²(theta/2)] pour un qubit.
"""

from collections.abc import Sequence

import numpy as np


def train(
    target_bits: Sequence[str],
    n_qubits: int,
    ansatz: str,
    optimizer: str,
    shots: int | None = None,
) -> tuple[np.ndarray, dict]:
    """Entraîne l'ansatz sur la mélodie cible ; renvoie (paramètres, historique)."""
    raise NotImplementedError
