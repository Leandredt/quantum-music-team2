"""Capacité des ansatz : peuvent-ils représenter une vraie mélodie, et avec combien de paramètres ?

Ce n'est pas l'étude de l'entraînement (optimiseurs, tirs, convergence : partie de Valentine).
On cherche seulement s'il EXISTE des angles qui reproduisent la mélodie, avec un optimiseur
standard (SciPy L-BFGS-B) sur les probabilités exactes et plusieurs départs aléatoires.

- ansatz table : solution analytique (angles 0 ou π), 2T paramètres ;
- ansatz reupload : L = 1 à 5 couches, avec et sans CNOT, 4L paramètres (2 qubits).

Produit figures/capacite_ansatz.png et results/capacite.json.
Lancement : PYTHONPATH=src python experiments/capacite.py   (quelques minutes)
"""

import time

import matplotlib.pyplot as plt
import numpy as np
from common import BLUE, INK_2, ORANGE, report, save_figure, save_results
from scipy.optimize import minimize

from quantum_music.circuits import Ansatz, n_params, probability_table, sample

N_QUBITS, SEEDS, LAYERS, SHOTS, MAX_SHOTS = 2, 5, (1, 2, 3, 4, 5), 200, 200_000
INDEX = {"Do": 0, "Ré": 1, "Mi": 2, "Fa": 3}  # indice = int(bits, 2) ; 01 -> Ré
MELODIES = {
    "Frère Jacques (8 notes)": ["Do", "Ré", "Mi", "Do", "Do", "Ré", "Mi", "Do"],
    "Au clair de la lune (11 notes)": ["Do", "Do", "Do", "Ré", "Mi", "Ré", "Do", "Mi", "Ré", "Ré", "Do"],
}


def fit(ansatz: Ansatz, target: np.ndarray, seed: int):
    rows = np.arange(target.size)

    def loss(w):  # entropie croisée moyenne
        return -np.mean(np.log(probability_table(w, N_QUBITS, ansatz)[rows, target] + 1e-12))

    x0 = np.random.default_rng(seed).uniform(-np.pi, np.pi, n_params(N_QUBITS, ansatz))
    return minimize(loss, x0, method="L-BFGS-B")


def margin_and_shots(probs: np.ndarray, target: np.ndarray) -> tuple[float, int]:
    """Marge minimale P(cible) − P(meilleure autre note), et tirs conseillés pour le vote.

    Écart des comptes entre la cible et sa rivale : moyenne N·m, variance ≈ N·(p1 + p2).
    Le vote est juste avec une probabilité ≈ Φ(m·√N / √(p1 + p2)) ; on vise 3 écarts types,
    soit N ≥ 9·(p1 + p2) / m² à chaque position.
    """
    rows = np.arange(target.size)
    p1 = probs[rows, target]
    others = probs.copy()
    others[rows, target] = -1
    p2 = others.max(axis=1)
    m = p1 - p2
    needed = int(np.ceil(np.max(9 * (p1 + p2) / np.maximum(m, 1e-9) ** 2)))
    return float(m.min()), needed


def majority(params, ansatz: Ansatz, shots: int) -> list[int]:
    notes = []
    for t in range(ansatz.n_positions):
        bits = sample(params, t, N_QUBITS, ansatz, shots=shots, seed=100 + t)
        values, counts = np.unique(bits, return_counts=True)
        notes.append(int(values[counts.argmax()], 2))
    return notes


results, checks = {}, {}
for name, melody in MELODIES.items():
    target = np.array([INDEX[n] for n in melody])
    T = target.size

    # Table : qubit q vaut 1 si son angle vaut π (Ré = 01 met le qubit 0 à 1).
    table = Ansatz("table", T)
    angles = np.ravel([[np.pi * (k & 1), np.pi * (k >> 1)] for k in target])
    p_table = probability_table(angles, N_QUBITS, table)[np.arange(T), target]
    entry = {"table": {"parametres": n_params(N_QUBITS, table), "p_cible_min": float(p_table.min())},
             "reupload": []}

    for entangle in (False, True):
        for layers in LAYERS:
            ansatz = Ansatz("reupload", T, layers, entangle)
            start = time.perf_counter()
            runs = [fit(ansatz, target, s) for s in range(SEEDS)]
            best = min(runs, key=lambda r: r.fun)
            probs = probability_table(best.x, N_QUBITS, ansatz)
            p = probs[np.arange(T), target]
            accurate = [bool(np.all(probability_table(r.x, N_QUBITS, ansatz).argmax(1) == target))
                        for r in runs]
            row = {
                "couches": layers,
                "cnot": entangle,
                "parametres": n_params(N_QUBITS, ansatz),
                "exactitude": float(np.mean(probs.argmax(1) == target)),
                "p_cible_moyenne": float(p.mean()),
                "p_cible_min": float(p.min()),
                "departs_a_100_pourcent": f"{sum(accurate)}/{SEEDS}",
                "secondes": round(time.perf_counter() - start, 1),
            }
            if row["exactitude"] == 1.0:
                margin, needed = margin_and_shots(probs, target)
                shots = max(SHOTS, needed)
                row["marge_min"] = margin
                row["tirs_conseilles"] = needed
                row["vote_200_tirs_correct"] = majority(best.x, ansatz, SHOTS) == target.tolist()
                if shots <= MAX_SHOTS:
                    row["vote_tirs_conseilles_correct"] = (
                        majority(best.x, ansatz, shots) == target.tolist())
                row["parametres_optimaux"] = best.x.tolist()
            entry["reupload"].append(row)
            print(f"{name} | CNOT={int(entangle)} L={layers} | {row['parametres']:2d} param. | "
                  f"exactitude {row['exactitude']:.2f} | P min {row['p_cible_min']:.3f} | "
                  f"{row['departs_a_100_pourcent']} départs | {row['secondes']} s", flush=True)
    results[name] = entry

    perfect = [r for r in entry["reupload"] if r["exactitude"] == 1.0]
    checks[f"{name} : table analytique, P(cible) = 1 partout"] = bool(p_table.min() > 1 - 1e-12)
    checks[f"{name} : un ansatz reupload à moins de 2T paramètres atteint 100 %"] = any(
        r["parametres"] < 2 * T for r in perfect)
    testable = [r for r in perfect if "vote_tirs_conseilles_correct" in r]
    checks[f"{name} : vote correct avec les tirs conseillés par la marge (≤ {MAX_SHOTS})"] = bool(
        testable) and all(r["vote_tirs_conseilles_correct"] for r in testable)

# Coût d'une évaluation, pour dimensionner l'entraînement.
ansatz = Ansatz("reupload", 8, 3, True)
w = np.zeros(n_params(N_QUBITS, ansatz))
start = time.perf_counter()
for _ in range(50):
    probability_table(w, N_QUBITS, ansatz)
per_table = (time.perf_counter() - start) / 50
timing = {
    "tableau_exact_T8_L3_secondes": per_table,
    "pas_de_gradient_par_decalage_secondes": 2 * w.size * per_table,
}
print(f"tableau exact (T=8, L=3) : {per_table * 1e3:.1f} ms ; "
      f"pas de gradient par décalage : {2 * w.size * per_table:.2f} s")

fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.8), sharey=True, layout="constrained")
for ax, (name, entry) in zip(axes, results.items()):
    for entangle, color, marker, label in ((True, BLUE, "o", "avec CNOT"),
                                           (False, ORANGE, "s", "sans CNOT")):
        rows = [r for r in entry["reupload"] if r["cnot"] == entangle]
        x = [r["couches"] for r in rows]
        y = [r["p_cible_min"] for r in rows]
        ax.plot(x, y, color=color, label=label)
        for r in rows:
            full = r["exactitude"] == 1.0
            ax.plot(r["couches"], r["p_cible_min"], marker, color=color, markersize=7,
                    markerfacecolor=color if full else "white", markeredgewidth=1.5,
                    zorder=4 if entangle else 3)  # CNOT devant : visible si superposé
    ax.axhline(0.25, color=INK_2, linewidth=1, linestyle=":", label="hasard (1/4)")
    ax.set_title(name, fontsize=10)
    ax.set_xticks(LAYERS)
    ax.set_xlabel("couches L (paramètres = 4L)")
axes[0].set_ylabel("probabilité de la note la moins bien apprise")
axes[0].set_ylim(0, 1)
axes[0].legend(loc="upper left", fontsize=8)
fig.suptitle("Ansatz reupload à 2 qubits : probabilité de la note la moins bien apprise",
             fontsize=11, fontweight="bold")
fig.supxlabel("Marqueur plein : toutes les notes justes (exactitude 100 %). "
              f"Meilleur de {SEEDS} départs aléatoires, probabilités exactes.",
              color=INK_2, fontsize=8)
save_figure(fig, "capacite_ansatz")

verified = report("Capacité", checks)
save_results("capacite", {"encodage_position": "x_t = 2πt/T", "departs": SEEDS,
                          "melodies": MELODIES, "resultats": results, "temps": timing,
                          "criteres": checks, "verifie": verified})
