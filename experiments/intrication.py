"""Limite des états produits : la cible « 50 % Do, 50 % Fa » (motif de l'état de Bell).

Sans CNOT, l'état est un produit ; on balaie toute la grille d'angles et on mesure la
distance de variation totale (DVT) minimale à la cible. Avec une CNOT, les angles
analytiques (π/2, 0) donnent la cible exactement. Produit figures/intrication_bell.png.

Lancement : PYTHONPATH=src python experiments/intrication.py
"""

import matplotlib.pyplot as plt
import numpy as np
from common import INK, INK_2, report, save_figure, save_results

from quantum_music.circuits import Ansatz, probability_table

BELL = np.array([0.5, 0.0, 0.0, 0.5])  # colonnes 00, 01, 10, 11
PRODUCT = Ansatz("table", n_positions=1)
ENTANGLED = Ansatz("table", n_positions=1, entangle=True)


def tvd(p: np.ndarray) -> float:
    return 0.5 * float(np.abs(p - BELL).sum())


grid = np.linspace(0, 2 * np.pi, 181)  # pas de 2°
dist = np.array([[tvd(probability_table([a, b], 2, PRODUCT)[0]) for a in grid] for b in grid])
i, j = np.unravel_index(dist.argmin(), dist.shape)
best_product = float(dist.min())
best_angles = (float(grid[j]), float(grid[i]))  # (qubit 0, qubit 1)
entangled = tvd(probability_table([np.pi / 2, 0.0], 2, ENTANGLED)[0])
bound = np.sqrt(2) - 1

fig, ax = plt.subplots(figsize=(5.2, 4.2))
im = ax.imshow(dist, origin="lower", extent=[0, 2 * np.pi, 0, 2 * np.pi], cmap="Blues_r",
               vmin=bound, vmax=1)
ax.plot(*best_angles, "o", color="white", markeredgecolor=INK, markersize=7)
label = f"minimum {best_product:.3f}\n(borne √2 − 1 = {bound:.3f})".replace(".", ",")
ax.annotate(label, best_angles, xytext=(best_angles[0] + 0.5, best_angles[1] + 0.9), color=INK,
            fontsize=8, bbox={"boxstyle": "round", "fc": "white", "ec": "none", "alpha": 0.9},
            arrowprops={"arrowstyle": "-", "color": INK, "lw": 0.8})
ticks, labels = [0, np.pi, 2 * np.pi], ["0", "π", "2π"]
ax.set_xticks(ticks, labels)
ax.set_yticks(ticks, labels)
ax.grid(False)
ax.set_xlabel("angle du qubit 0 (rad)")
ax.set_ylabel("angle du qubit 1 (rad)")
ax.set_title("Sans CNOT : distance à la cible 50 % Do / 50 % Fa")
cbar = fig.colorbar(im, ax=ax, shrink=0.85)
cbar.set_label("distance de variation totale", color=INK_2)
save_figure(fig, "intrication_bell")

checks = {
    "sans CNOT : minimum sur la grille ≥ √2 − 1 (borne théorique)": best_product >= bound - 1e-9,
    "sans CNOT : minimum à moins de 0,005 de √2 − 1": abs(best_product - bound) < 0.005,
    "avec CNOT : cible atteinte exactement (DVT < 1e-12)": entangled < 1e-12,
}
verified = report("Intrication", checks)
save_results(
    "intrication",
    {
        "cible": {"00": 0.5, "01": 0.0, "10": 0.0, "11": 0.5},
        "grille_points": int(grid.size**2),
        "dvt_min_sans_cnot": best_product,
        "angles_min_sans_cnot": best_angles,
        "borne_theorique": bound,
        "dvt_avec_cnot": entangled,
        "criteres": checks,
        "verifie": verified,
    },
)
