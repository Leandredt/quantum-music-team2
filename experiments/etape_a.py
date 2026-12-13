"""Étape A : un qubit, une porte RY, une mesure.

Vérifie P(0) = cos²(θ/2) en calcul exact, puis que les fréquences mesurées restent
dans la marge statistique attendue. Produit figures/etape_a_probabilites.png.

Lancement : PYTHONPATH=src python experiments/etape_a.py
"""

import matplotlib.pyplot as plt
import numpy as np
from common import BLUE, INK, INK_2, ORANGE, report, save_figure, save_results

from quantum_music.circuits import Ansatz, probabilities, sample

ONE = Ansatz("table", n_positions=1)
THETA_B = 2 * np.arccos(np.sqrt(0.8))

thetas = np.linspace(0, 2 * np.pi, 61)
theory = np.cos(thetas / 2) ** 2
exact = np.array([probabilities([th], 0, 1, ONE)["0"] for th in thetas])

measured, within = {}, {}
for shots in (100, 1000):
    freq = np.array(
        [probabilities([th], 0, 1, ONE, shots=shots, seed=i)["0"] for i, th in enumerate(thetas)]
    )
    sigma = np.sqrt(theory * (1 - theory) / shots)
    # À θ = 0 ou 2π la probabilité vaut 1 : sigma nul, la mesure doit être exacte.
    ok = np.abs(freq - theory) <= np.maximum(3 * sigma, 1e-12)
    measured[shots], within[shots] = freq, float(ok.mean())

bits = sample([THETA_B], 0, 1, ONE, shots=16, seed=1)
freq_b = probabilities([THETA_B], 0, 1, ONE, shots=10_000, seed=2)["0"]

fig, ax = plt.subplots(figsize=(6.4, 3.6))
sigma100 = np.sqrt(theory * (1 - theory) / 100)
ax.fill_between(thetas, theory - 3 * sigma100, theory + 3 * sigma100, color=BLUE, alpha=0.12,
                linewidth=0, label="marge ±3σ pour 100 tirs (critère)")
ax.plot(thetas, theory, color=BLUE, label="théorie cos²(θ/2)")
ax.plot(thetas, measured[100], "o", color=ORANGE, markersize=4, label="mesuré, 100 tirs")
ax.plot(thetas, measured[1000], "s", color=INK, markersize=3, label="mesuré, 1 000 tirs")
ax.axvline(THETA_B, color=INK_2, linewidth=1, linestyle="--")
ax.annotate("θ = 0,927 rad\nP(Do) = 0,8", (THETA_B, 0.8), xytext=(1.6, 0.92), color=INK_2,
            fontsize=8, arrowprops={"arrowstyle": "-", "color": INK_2, "lw": 0.8})
ax.set_xticks([0, np.pi / 2, np.pi, 3 * np.pi / 2, 2 * np.pi], ["0", "π/2", "π", "3π/2", "2π"])
ax.set_xlabel("angle θ de la porte RY (rad)")
ax.set_ylabel("probabilité de mesurer 0 (Do)")
ax.set_title("Étape A : probabilité de Do selon l'angle, théorie et mesures")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, fontsize=8)
save_figure(fig, "etape_a_probabilites")

checks = {
    "calcul exact = cos²(θ/2) à 1e-12 près sur 61 angles": bool(np.max(np.abs(exact - theory)) < 1e-12),
    "≥ 95 % des mesures à 100 tirs dans ±3σ": within[100] >= 0.95,
    "≥ 95 % des mesures à 1 000 tirs dans ±3σ": within[1000] >= 0.95,
    "θ_B donne P(Do) = 0,8 exactement": abs(probabilities([THETA_B], 0, 1, ONE)["0"] - 0.8) < 1e-12,
    "10 000 tirs à θ_B : fréquence dans ±3σ de 0,8": abs(freq_b - 0.8) <= 3 * np.sqrt(0.16 / 10_000),
}
verified = report("Étape A", checks)
save_results(
    "etape_a",
    {
        "ecart_max_exact": float(np.max(np.abs(exact - theory))),
        "part_dans_3_sigma": {str(k): v for k, v in within.items()},
        "theta_b": THETA_B,
        "frequence_do_10000_tirs_theta_b": freq_b,
        "suite_16_mesures_theta_b": bits,
        "criteres": checks,
        "verifie": verified,
    },
)
