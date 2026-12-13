"""Outils partagés par les scripts d'expérience : chemins, style des figures, sauvegarde."""

import json
import platform
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import qiskit
import qiskit_aer

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "figures"
RESULTS = ROOT / "results"

# Palette catégorielle validée (ordre fixe) et encres de texte.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK_2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update(
    {
        "figure.dpi": 150,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
        "font.size": 10,
        "axes.edgecolor": INK_2,
        "axes.labelcolor": INK,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": INK_2,
        "ytick.color": INK_2,
        "legend.frameon": False,
        "lines.linewidth": 2,
    }
)


def save_figure(fig, name: str) -> Path:
    FIGURES.mkdir(exist_ok=True)
    path = FIGURES / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def save_results(name: str, data: dict) -> Path:
    """Écrit results/<name>.json avec les versions utilisées, pour la traçabilité."""
    RESULTS.mkdir(exist_ok=True)
    data = {
        "date": date.today().isoformat(),
        "versions": {
            "python": platform.python_version(),
            "qiskit": qiskit.__version__,
            "qiskit_aer": qiskit_aer.__version__,
        },
        **data,
    }
    path = RESULTS / f"{name}.json"
    text = json.dumps(data, indent=2, ensure_ascii=False, default=lambda o: o.item())
    path.write_text(text + "\n", encoding="utf-8")
    return path


def report(name: str, checks: dict[str, bool]) -> bool:
    """Affiche chaque critère de vérification et renvoie True si tous passent."""
    for label, ok in checks.items():
        print(f"  [{'OK' if ok else 'ÉCHEC'}] {label}")
    verdict = all(checks.values())
    print(f"{name} : {'vérifié' if verdict else 'NON VÉRIFIÉ'}")
    return verdict
