"""Choix de l'encodage de la position : x_t = 2πt/T ou x_t = πt/T ?

L'ansatz reupload reçoit la position t par l'angle x_t. On compare deux encodages, à budget
égal (L = 1 à 4 couches, avec et sans CNOT, 3 départs aléatoires, L-BFGS-B sur l'entropie
croisée exacte), sur les deux mélodies de experiments/capacite.py.

Critère : pour chaque mélodie, le plus petit nombre de couches qui donne 100 % de notes justes
ne doit pas être plus grand avec 2πt/T qu'avec πt/T.

Produit results/encodage_position.json (pas de figure : le tableau suffit).
Lancement : PYTHONPATH=src python experiments/encodage_position.py   (1 à 2 minutes)
"""

import numpy as np
from common import report, save_results
from scipy.optimize import minimize

from quantum_music import circuits
from quantum_music.circuits import Ansatz, n_params, probability_table

N_QUBITS, SEEDS, LAYERS = 2, 3, (1, 2, 3, 4)
INDEX = {"Do": 0, "Ré": 1, "Mi": 2, "Fa": 3}
MELODIES = {
    "Frère Jacques (8 notes)": ["Do", "Ré", "Mi", "Do", "Do", "Ré", "Mi", "Do"],
    "Au clair de la lune (11 notes)": ["Do", "Do", "Do", "Ré", "Mi", "Ré", "Do", "Mi", "Ré", "Ré", "Do"],
}
# On remplace temporairement la fonction d'encodage du module : build_circuit l'appelle.
ENCODINGS = {
    "2πt/T": lambda t, T: 2 * np.pi * t / T,
    "πt/T": lambda t, T: np.pi * t / T,
}


def accuracy(ansatz: Ansatz, target: np.ndarray) -> float:
    rows = np.arange(target.size)

    def loss(w):
        return -np.mean(np.log(probability_table(w, N_QUBITS, ansatz)[rows, target] + 1e-12))

    best = min((minimize(loss, np.random.default_rng(s).uniform(-np.pi, np.pi,
                                                                 n_params(N_QUBITS, ansatz)),
                         method="L-BFGS-B") for s in range(SEEDS)), key=lambda r: r.fun)
    return float(np.mean(probability_table(best.x, N_QUBITS, ansatz).argmax(1) == target))


original = circuits.position_angle
results, smallest = {}, {}
try:
    for enc_name, enc in ENCODINGS.items():
        circuits.position_angle = enc
        for name, melody in MELODIES.items():
            target = np.array([INDEX[n] for n in melody])
            rows = []
            for entangle in (False, True):
                for layers in LAYERS:
                    acc = accuracy(Ansatz("reupload", target.size, layers, entangle), target)
                    rows.append({"couches": layers, "cnot": entangle, "exactitude": acc})
                    print(f"{enc_name:6s} | {name} | CNOT={int(entangle)} L={layers} | "
                          f"exactitude {acc:.2f}", flush=True)
            results.setdefault(name, {})[enc_name] = rows
            perfect = [r["couches"] for r in rows if r["exactitude"] == 1.0]
            smallest[(name, enc_name)] = min(perfect) if perfect else None
finally:
    circuits.position_angle = original


def shown(v):
    return f"dès L = {v}" if v is not None else f"jamais jusqu'à L = {max(LAYERS)}"


checks = {}
for name in MELODIES:
    a, b = smallest[(name, "2πt/T")], smallest[(name, "πt/T")]
    checks[f"{name} : 100 % de notes justes avec 2πt/T {shown(a)}, avec πt/T {shown(b)}"] = (
        a is not None and (b is None or a <= b))

verified = report("Encodage de la position", checks)
save_results("encodage_position", {
    "question": "encodage de la position dans l'ansatz reupload",
    "departs_aleatoires": SEEDS,
    "plus_petit_L_a_100_pourcent": {f"{n} | {e}": v for (n, e), v in smallest.items()},
    "resultats": results,
    "verifications": checks,
    "verifie": verified,
})
