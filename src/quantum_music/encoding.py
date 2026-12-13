"""Correspondance entre notes et chaînes de bits.

Responsable : Thomas.

Convention commune (vérifiée par tests/test_conventions.py) : chaînes de bits dans
l'ordre de Qiskit, qubit 0 à droite. Avec deux qubits : 00 -> Do, 01 -> Ré, 10 -> Mi,
11 -> Fa. L'entier int(bits, 2) est l'indice de la note dans Statevector.probabilities().
"""


def melody_to_bits(notes: list[str], n_qubits: int) -> list[str]:
    """Convertit une mélodie en chaînes de bits : ['Do', 'Ré'] -> ['00', '01'] (n_qubits = 2)."""
    raise NotImplementedError


def bits_to_melody(bits: list[str]) -> list[str]:
    """Opération inverse : ['00', '01'] -> ['Do', 'Ré']."""
    raise NotImplementedError
