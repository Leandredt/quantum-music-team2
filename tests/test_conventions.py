"""Fixe la convention d'ordre des bits utilisée par tout le projet.

Qiskit écrit le qubit 0 à droite : si seul le qubit 0 vaut 1, la chaîne est '01'.
"""

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator


def test_qubit_0_est_le_bit_de_droite():
    qc = QuantumCircuit(2)
    qc.x(0)
    assert Statevector(qc).probabilities_dict() == {"01": 1.0}


def test_indice_entier_egal_valeur_binaire_de_la_chaine():
    qc = QuantumCircuit(2)
    qc.x(1)
    assert Statevector(qc).probabilities()[int("10", 2)] == 1.0


def test_mesures_aer_dans_le_meme_ordre():
    qc = QuantumCircuit(2)
    qc.x(0)
    qc.measure_all()
    counts = AerSimulator(seed_simulator=0).run(qc, shots=10).result().get_counts()
    assert counts == {"01": 10}
