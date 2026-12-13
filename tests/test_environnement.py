"""Protège contre un défaut de Qiskit 2.6.2 constaté le 13 décembre 2026.

Avec Qiskit 2.6.2, importer Qiskit dans un fil d'exécution qui se termine, puis créer un
circuit dans un autre fil, fait planter Python (erreur de segmentation). Streamlit fait
exactement cela : chaque exécution du script tourne dans un nouveau fil. Qiskit 2.3.1 n'a
pas ce défaut ; d'où la version fixée dans requirements.txt. Le test tourne dans un
processus séparé pour qu'un plantage le fasse échouer sans arrêter les autres tests.
"""

import subprocess
import sys

SCRIPT = """
import threading

def use():
    from qiskit import QuantumCircuit
    QuantumCircuit(1).ry(0.3, 0)

for _ in range(3):
    thread = threading.Thread(target=use)
    thread.start()
    thread.join()
"""


def test_qiskit_utilisable_dans_des_fils_successifs():
    result = subprocess.run([sys.executable, "-c", SCRIPT], capture_output=True, timeout=120,
                            check=False)
    assert result.returncode == 0, result.stderr.decode()[-500:]
