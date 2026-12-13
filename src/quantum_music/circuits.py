"""Circuits quantiques paramétrés (ansatz) conditionnés par la position t.

Responsable : Léandre. Rapport détaillé : report/circuits.md.

Deux familles d'ansatz, décrites par la classe `Ansatz` :

- ``table`` : à chaque position t, une porte RY par qubit avec ses propres angles
  (étapes A, B et C1). Paramètres : ``params[t * n_qubits + q]``.
  Avec ``entangle=True``, une chaîne de CNOT suit les RY.
- ``reupload`` : paramètres partagés par toutes les positions (étape C2). La position est
  encodée par l'angle x_t = 2πt/T, ré-injecté à chaque couche :
  RY(x_t), puis RZ(β), puis RY(α) sur chaque qubit, puis CNOT en chaîne si ``entangle``.
  Paramètres : ``params[2 * (l * n_qubits + q) + k]`` avec k = 0 pour β, k = 1 pour α.

Chaque paramètre entraînable apparaît dans une seule porte de rotation : la règle du
décalage de paramètre est donc exacte (vérifié par tests/test_circuits.py).

Modes de calcul :

- ``shots=None`` : probabilités exactes (Statevector), pour l'entraînement ;
- ``shots=N`` : N mesures simulées avec Aer, pour la reconstruction.

Convention de bits : celle de Qiskit, qubit 0 à droite. La colonne ``int(bits, 2)`` de
`probability_table` correspond à la chaîne ``bits``.
"""

import threading
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import Parameter, ParameterVector
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator

KINDS = ("table", "reupload")


@dataclass(frozen=True)
class Ansatz:
    """Description d'un ansatz : famille, longueur de la mélodie, couches, intrication."""

    kind: str
    n_positions: int
    n_layers: int = 1
    entangle: bool = False

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValueError(f"famille d'ansatz inconnue : {self.kind!r} (choix : {KINDS})")
        if self.n_positions < 1:
            raise ValueError("n_positions doit valoir au moins 1")
        if self.n_layers < 1:
            raise ValueError("n_layers doit valoir au moins 1")
        if self.kind == "table" and self.n_layers != 1:
            raise ValueError("l'ansatz table n'a qu'une couche")


def n_params(n_qubits: int, ansatz: Ansatz) -> int:
    """Nombre de paramètres entraînables."""
    if ansatz.kind == "table":
        return ansatz.n_positions * n_qubits
    return 2 * n_qubits * ansatz.n_layers


def position_angle(t: int, n_positions: int) -> float:
    """Angle d'encodage de la position : x_t = 2πt/T."""
    return 2 * np.pi * t / n_positions


def _entangle(qc: QuantumCircuit, n_qubits: int) -> None:
    for q in range(n_qubits - 1):
        qc.cx(q, q + 1)


# Un cache par fil d'exécution : Streamlit exécute les sessions dans des fils parallèles,
# chaque fil garde ainsi ses propres objets Qiskit, sans partage entre fils.
_LOCAL = threading.local()


def _template(n_qubits: int, ansatz: Ansatz) -> tuple[QuantumCircuit, Parameter, ParameterVector]:
    """Circuit symbolique construit une seule fois par fil (paramètre de position x, angles w)."""
    cache = _LOCAL.__dict__.setdefault("templates", {})
    key = (n_qubits, ansatz)
    if key not in cache:
        cache[key] = _build_template(n_qubits, ansatz)
    return cache[key]


def _build_template(
    n_qubits: int, ansatz: Ansatz
) -> tuple[QuantumCircuit, Parameter, ParameterVector]:
    x = Parameter("x")
    if ansatz.kind == "table":
        w = ParameterVector("θ", n_qubits)
        qc = QuantumCircuit(n_qubits)
        for q in range(n_qubits):
            qc.ry(w[q], q)
        if ansatz.entangle:
            _entangle(qc, n_qubits)
        return qc, x, w

    w = ParameterVector("w", n_params(n_qubits, ansatz))
    qc = QuantumCircuit(n_qubits)
    for layer in range(ansatz.n_layers):
        for q in range(n_qubits):
            k = 2 * (layer * n_qubits + q)
            qc.ry(x, q)
            qc.rz(w[k], q)
            qc.ry(w[k + 1], q)
        if ansatz.entangle:
            _entangle(qc, n_qubits)
    return qc, x, w


def symbolic_circuit(n_qubits: int, ansatz: Ansatz) -> QuantumCircuit:
    """Circuit avec ses paramètres symboliques (x : position ; θ ou w : angles), pour l'affichage."""
    return _template(n_qubits, ansatz)[0].copy()


def _check(params: Sequence[float], t: int, n_qubits: int, ansatz: Ansatz) -> np.ndarray:
    if n_qubits < 1:
        raise ValueError("n_qubits doit valoir au moins 1")
    values = np.asarray(params, dtype=float).ravel()
    expected = n_params(n_qubits, ansatz)
    if values.size != expected:
        raise ValueError(f"{expected} paramètres attendus, {values.size} reçus")
    if not 0 <= t < ansatz.n_positions:
        raise ValueError(f"position t={t} hors de [0, {ansatz.n_positions - 1}]")
    return values


def build_circuit(
    params: Sequence[float], t: int, n_qubits: int, ansatz: Ansatz
) -> QuantumCircuit:
    """Circuit de l'ansatz à la position t, angles affectés, sans mesure."""
    values = _check(params, t, n_qubits, ansatz)
    qc, x, w = _template(n_qubits, ansatz)
    if ansatz.kind == "table":
        return qc.assign_parameters(dict(zip(w, values[t * n_qubits : (t + 1) * n_qubits])))
    bindings = dict(zip(w, values))
    bindings[x] = position_angle(t, ansatz.n_positions)
    return qc.assign_parameters(bindings)


def _run(qc: QuantumCircuit, shots: int, seed: int | None, memory: bool):
    if shots < 1:
        raise ValueError("shots doit valoir au moins 1")
    measured = qc.measure_all(inplace=False)
    options = {"shots": shots, "memory": memory}
    if seed is not None:
        options["seed_simulator"] = seed
    simulator = _LOCAL.__dict__.setdefault("simulator", AerSimulator())
    return simulator.run(measured, **options).result()


def _vector(qc: QuantumCircuit, n_qubits: int, shots: int | None, seed: int | None) -> np.ndarray:
    if shots is None:
        return Statevector(qc).probabilities()
    counts = _run(qc, shots, seed, memory=False).get_counts()
    p = np.zeros(2**n_qubits)
    for bits, c in counts.items():
        p[int(bits, 2)] = c / shots
    return p


def probabilities(
    params: Sequence[float],
    t: int,
    n_qubits: int,
    ansatz: Ansatz,
    shots: int | None = None,
    seed: int | None = None,
) -> dict[str, float]:
    """Probabilité de chaque chaîne de bits à la position t (toutes les chaînes, même nulles).

    Exacte si ``shots`` vaut None, sinon fréquences observées sur ``shots`` mesures.
    """
    p = _vector(build_circuit(params, t, n_qubits, ansatz), n_qubits, shots, seed)
    return {format(i, f"0{n_qubits}b"): float(v) for i, v in enumerate(p)}


def probability_table(
    params: Sequence[float],
    n_qubits: int,
    ansatz: Ansatz,
    shots: int | None = None,
    seed: int | None = None,
) -> np.ndarray:
    """Tableau (T, 2**n_qubits) : ligne t, colonne int(bits, 2). Pratique pour le coût."""
    rows = []
    for t in range(ansatz.n_positions):
        s = None if seed is None else seed + t
        rows.append(_vector(build_circuit(params, t, n_qubits, ansatz), n_qubits, shots, s))
    return np.array(rows)


def sample(
    params: Sequence[float],
    t: int,
    n_qubits: int,
    ansatz: Ansatz,
    shots: int,
    seed: int | None = None,
) -> list[str]:
    """Suite ordonnée des résultats de mesure à la position t (une chaîne de bits par tir)."""
    qc = build_circuit(params, t, n_qubits, ansatz)
    return list(_run(qc, shots, seed, memory=True).get_memory())
