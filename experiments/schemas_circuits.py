"""Schémas des circuits pour le rapport (figures/circuit_*.png).

Lancement : PYTHONPATH=src python experiments/schemas_circuits.py
"""

from common import save_figure

from quantum_music.circuits import Ansatz, symbolic_circuit

CASES = {
    "circuit_etape_a": (1, Ansatz("table", 1)),
    "circuit_table_cnot": (2, Ansatz("table", 1, entangle=True)),
    "circuit_reupload": (2, Ansatz("reupload", 8, n_layers=2, entangle=True)),
}

for name, (n_qubits, ansatz) in CASES.items():
    qc = symbolic_circuit(n_qubits, ansatz).measure_all(inplace=False)
    save_figure(qc.draw("mpl", style="bw", fold=-1), name)
    print(f"{name} : {qc.num_parameters} paramètres symboliques, profondeur {qc.depth()}")
